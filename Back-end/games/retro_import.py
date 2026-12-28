import hashlib
import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import PurePosixPath

from django.db import transaction
from django.utils import timezone
from django.utils.text import slugify

from .models import ArquivoRetroDrive, ArteRetroDrive, Categoria, Jogo, Plataforma, RETRO_FORMATS, VersaoRetro
from .retro_drive import DRIVE_ID, FOLDER


ALIASES = {
    'ps1': 'playstation-1', 'psx': 'playstation-1', 'ps2': 'playstation-2', 'nds': 'nintendo-ds',
    '3ds': 'nintendo-3ds', 'n64': 'nintendo-64', 'gb': 'game-boy', 'gbc': 'game-boy-color',
    'gba': 'game-boy-advance', 'snes': 'super-nintendo', 'sfc': 'super-nintendo',
    'genesis': 'mega-drive', 'megadrive': 'mega-drive', 'md': 'mega-drive', 'mastersystem': 'master-system',
    'sms': 'master-system', 'gamegear': 'game-gear', 'gg': 'game-gear', 'a2600': 'atari-2600',
    'atari2600': 'atari-2600', 'neogeo': 'neo-geo', 'ngpc': 'neo-geo-pocket-color',
    'pce': 'pc-engine', 'ws': 'wonderswan', 'wsc': 'wonderswan', 'gc': 'gamecube',
}
ROOTS = {'games', 'onlinegames', 'homegames', 'system', 'gamepictures'}
IMAGE_FORMATS = {'.png', '.jpg', '.jpeg', '.webp'}
REGIONS = {key: value for key, value in (
    ('usa', 'Estados Unidos'), ('us', 'Estados Unidos'), ('europe', 'Europa'), ('eur', 'Europa'),
    ('japan', 'Japão'), ('jp', 'Japão'), ('brazil', 'Brasil'), ('br', 'Brasil'), ('world', 'Mundial'),
)}
LANGUAGES = {'pt': 'Português', 'pt-br': 'Português (Brasil)', 'portuguese': 'Português', 'portugues': 'Português',
             'en': 'Inglês', 'english': 'Inglês', 'ja': 'Japonês', 'japanese': 'Japonês',
             'es': 'Espanhol', 'fr': 'Francês', 'de': 'Alemão', 'it': 'Italiano'}
MARKERS = re.compile(r'\s*[\[(]([^\])]+)[\])]')
MULTIPART = re.compile(r'(?i)^(.+)\.(zip|7z|rar)\.(\d{2,3})$')
RAR_PART = re.compile(r'(?i)^(.+)\.part(\d+)\.rar$')
SPLIT_ARCHIVE = re.compile(r'(?i)^(.+)\.([rz])(\d{2})$')
AUX_FOLDER = {'bios', 'firmware', 'firmwares', 'config', 'configs', 'saves', 'save', 'shaders', 'fonts', 'themes',
              'min-logo', 'logo', 'logos', 'preview', 'previews', 'images', 'previews-2', 'images-2'}


def key_for(*parts):
    return hashlib.sha256(json.dumps(parts, ensure_ascii=False).encode()).hexdigest()


@dataclass(frozen=True)
class Filename:
    title: str
    region: str
    language: str
    revision: str
    format: str
    part: int | None
    group: str


def parse_filename(name):
    match = MULTIPART.fullmatch(name) or RAR_PART.fullmatch(name) or SPLIT_ARCHIVE.fullmatch(name)
    if match:
        stem = match[1]
        if len(match.groups()) == 2:
            fmt, part = 'RAR', int(match[2])
        elif match[2].lower() in {'r', 'z'}:
            fmt, part = ('RAR', int(match[3]) + 1) if match[2].lower() == 'r' else ('ZIP', int(match[3]))
        else:
            fmt, part = match[2].upper(), int(match[3])
    else:
        stem = PurePosixPath(name).stem
        fmt, part = PurePosixPath(name).suffix[1:].upper(), None
    metadata = {'regions': [], 'languages': [], 'revision': []}

    def extract(marker):
        raw = marker.group(1).strip()
        items = [x.strip() for x in raw.split(',')]
        normalized = [slugify(x) for x in items]
        if all(x in REGIONS or x in LANGUAGES for x in normalized):
            metadata['regions'].extend(REGIONS[x] for x in normalized if x in REGIONS)
            metadata['languages'].extend(LANGUAGES[x] for x in normalized if x in LANGUAGES)
        elif any(x in LANGUAGES for x in normalized) or re.match(r'(?i)^(?:t[+-]|translation|tradu[cç][aã]o)', raw):
            metadata['languages'].extend(LANGUAGES[x] for x in normalized if x in LANGUAGES)
            metadata['revision'].append(raw)
        elif re.match(r'(?i)^(?:rev(?:ision)?[ ._-]*\w|v(?:er(?:sion)?)?[ ._-]*\d|disc\s*\d|track\s*\d|beta|proto)', raw):
            metadata['revision'].append(raw)
        else:
            return marker.group(0)
        return ''

    title = ' '.join(MARKERS.sub(extract, stem).split()).strip() or stem
    group = re.sub(r'(?i)\s*\(track\s*\d+\)\s*$', '', stem).strip()
    return Filename(title, ', '.join(dict.fromkeys(metadata['regions']))[:80],
                    ', '.join(dict.fromkeys(metadata['languages']))[:80],
                    ', '.join(metadata['revision'])[:80], fmt, part, group)


def platform_for(parts, platforms):
    for part in reversed(parts):
        slug = slugify(part)
        if value := platforms.get(ALIASES.get(slug, slug)):
            return value
    if parts[0].lower() == 'onlinegames' and 'fighting' in parts:
        return platforms.get('arcade')
    return None


def classify(item, parts, parsed):
    if item.get('mimeType') == FOLDER:
        return 'folder'
    suffix = PurePosixPath(item['name']).suffix.lower()
    section = parts[0].lower()
    folders = {slugify(part) for part in parts[1:]}
    bios_file = re.search(r'(?i)(?:^|[ _.-])(?:bios|firmware)(?:[ _.-]|$)', item['name'])
    if folders.intersection({'bios', 'firmware', 'firmwares'}) or bios_file:
        return 'bios'
    if suffix in IMAGE_FORMATS and not item.get('mimeType', '').startswith(('text/', 'video/', 'audio/')):
        return 'image'
    if section == 'system' or folders.intersection(AUX_FOLDER):
        return 'resource'
    mime = item.get('mimeType', '')
    if parsed.format in RETRO_FORMATS and not mime.startswith(('text/', 'image/', 'audio/', 'video/', 'application/vnd.google-apps.')):
        return 'game'
    return 'metadata'


def registered_item(root, item, platforms, report):
    item_id = item.get('id', '')
    name = item.get('name', '')
    parts = tuple(item.get('parts', ()))
    if not DRIVE_ID.fullmatch(item_id) or not name or len(name) > 512:
        return None
    raw_size = str(item.get('size') or '')
    size = int(raw_size) if raw_size.isdecimal() and len(raw_size) <= 18 else None
    permission = any(p.get('type') == 'anyone' and p.get('role') in {'reader', 'commenter', 'writer'}
                     and not p.get('deleted') for p in item.get('permissions', ()))
    resource_key = item.get('resourceKey') or ''
    parsed = parse_filename(name)
    kind = classify(item, parts or (name,), parsed)
    public = permission or item.get('public_listing') is True
    file = ArquivoRetroDrive(
        drive_id=item_id, raiz=root, caminho='/'.join(parts), nome=name, mime=(item.get('mimeType') or '')[:160],
        tamanho=size, checksum=(item.get('sha256Checksum') or item.get('md5Checksum') or '')[:64],
        modificado=(item.get('modifiedTime') or '')[:40], resource_key=resource_key if DRIVE_ID.fullmatch(resource_key) else '',
        tipo=kind, plataforma=platform_for(parts or (name,), platforms), visibilidade_publica=public,
        pode_baixar=item.get('capabilities', {}).get('canDownload') is True, visto_em=report,
    )
    return file, parsed, parts


def assemblies(records):
    groups = defaultdict(list)
    for file, parsed, parts in records:
        if file.tipo == 'game' and file.plataforma_id:
            groups[(file.plataforma_id, file.caminho, parsed.group.casefold())].append((file, parsed, parts))
    for group in groups.values():
        multipart = [(f, p, t) for f, p, t in group if p.part is not None]
        plain = [(f, p, t) for f, p, t in group if p.part is None]
        for fmt in dict.fromkeys(p.format for _, p, _ in multipart):
            members = [(f, p, t) for f, p, t in multipart if p.format == fmt]
            base = [entry for entry in plain if entry[1].format == fmt] if fmt in {'RAR', 'ZIP'} else []
            plain = [entry for entry in plain if entry not in base]
            numbers = sorted(p.part for _, p, _ in members)
            valid = numbers == list(range(1, max(numbers) + 1))
            old_style = any(SPLIT_ARCHIVE.fullmatch(f.nome) for f, _, _ in members)
            issue = (
                'Confirme se a última parte está presente.' if valid and (base or not old_style)
                else 'Partes ausentes, repetidas ou arquivo principal ausente.'
            )
            yield sorted(members, key=lambda entry: entry[1].part) + base, issue
        cues = [entry for entry in plain if entry[1].format == 'CUE']
        bins = [entry for entry in plain if entry[1].format == 'BIN']
        if cues:
            for cue in cues:
                yield [cue, *bins], ('Confirme os arquivos referenciados no CUE antes da aprovação.' if bins
                                      else 'CUE sem arquivo BIN correspondente.')
            plain = [entry for entry in plain if entry not in cues and entry not in bins]
        yield from (([entry], '') for entry in plain)


def save_images(records, games):
    by_key = {game.retro_drive_key: game for game in games}
    by_title = defaultdict(list)
    for game in games:
        by_title[slugify(game.titulo)].append(game)
    available_ids = {file.drive_id for file, _, _ in records if file.tipo == 'image'}
    old = ArteRetroDrive.objects.in_bulk(available_ids, field_name='arquivo_id')
    create, update = [], []
    for file, parsed, parts in records:
        if file.tipo != 'image':
            continue
        folder = {slugify(part) for part in parts}
        kind = ('banner' if folder.intersection({'type-bg', 'background', 'backgrounds'}) else
                'logo' if folder.intersection({'min-logo', 'logo', 'logos'}) else
                'console' if folder.intersection({'types', 'types-mini', 'type-illustrate'}) else 'cover')
        if file.plataforma_id:
            key = f'{file.plataforma.slug}:{slugify(parsed.title)}'[:240]
            game = by_key.get(key)
        else:
            matches = by_title[slugify(parsed.title)]
            game = matches[0] if len(matches) == 1 else None
        art = old.get(file.drive_id)
        if art:
            if not file.visibilidade_publica:
                art.aprovado = False
            if not art.jogo_id and kind == 'cover':
                art.jogo = game
            update.append(art)
        else:
            create.append(ArteRetroDrive(arquivo=file, jogo=game if kind == 'cover' else None, tipo=kind))
    ArteRetroDrive.objects.bulk_create(create, batch_size=500)
    ArteRetroDrive.objects.bulk_update(update, ['aprovado', 'jogo'], batch_size=500)
    return sum(1 for art in (*create, *update) if art.tipo == 'cover' and art.jogo_id is None)


@transaction.atomic
def persist_inventory(report, items, error_list, complete_api):
    platforms = {p.slug: p for p in Plataforma.objects.all()}
    records = {}
    for item in items:
        record = registered_item(report.raiz, item, platforms, report)
        if record:
            records[record[0].drive_id] = record
    rows = list(records.values())
    fields = ['raiz', 'caminho', 'nome', 'mime', 'tamanho', 'checksum', 'modificado', 'resource_key',
              'tipo', 'plataforma', 'visibilidade_publica', 'pode_baixar', 'presente', 'visto_em']
    old_files = {f.drive_id: f for f in ArquivoRetroDrive.objects.filter(raiz=report.raiz)}
    ArquivoRetroDrive.objects.bulk_create([row[0] for row in rows], batch_size=500, update_conflicts=True,
                                          update_fields=fields, unique_fields=['drive_id'])
    if not error_list and complete_api:
        removed = ArquivoRetroDrive.objects.filter(raiz=report.raiz, presente=True).exclude(visto_em=report)
        VersaoRetro.objects.filter(arquivos__in=removed).update(disponivel=False, status='pending')
        ArteRetroDrive.objects.filter(arquivo__in=removed).update(aprovado=False)
        removed.update(presente=False, pode_baixar=False)
    changed_assets = [file.drive_id for file, _, _ in rows if (old := old_files.get(file.drive_id))
                      and (old.checksum, old.modificado, old.tamanho) != (file.checksum, file.modificado, file.tamanho)]
    if changed_assets:
        ArteRetroDrive.objects.filter(arquivo_id__in=changed_assets).update(aprovado=False)

    old_games = {g.retro_drive_key: g for g in Jogo.objects.filter(retro_drive_key__isnull=False)}
    legacy = {g.arquivo_drive_id: g for g in Jogo.objects.filter(arquivo_drive_id__isnull=False, retro_drive_key__isnull=True)}
    categories = {}
    plans, new_games, activity = {}, {}, Counter()
    seen_hashes = set()
    ordered = sorted(rows, key=lambda row: (len(row[2]), row[0].caminho.casefold(), row[0].nome.casefold(), row[0].drive_id))
    for members, issue in assemblies(ordered):
        file, parsed, parts = members[0]
        platform = file.plataforma
        title = slugify(parsed.title)
        game_key = f'{platform.slug}:{title or key_for(parsed.title)[:10]}'[:240]
        checksums = tuple(f.checksum for f, _, _ in members)
        matching_checksum = all(checksums) and all(f.tamanho != 0 for f, _, _ in members)
        if matching_checksum and (platform.pk, checksums) in seen_hashes:
            activity['duplicados'] += 1
            continue
        if matching_checksum:
            seen_hashes.add((platform.pk, checksums))
        signature = key_for(*[(f.drive_id, f.checksum, f.modificado, f.tamanho, f.resource_key) for f, _, _ in members])
        version_key = key_for(report.raiz, game_key, file.caminho, parsed.group.casefold(), parsed.format,
                              file.drive_id if len(members) == 1 else '')
        if game_key not in old_games and game_key not in new_games:
            if current := legacy.get(file.drive_id):
                current.retro_drive_key = game_key
                current.publicado_retro = False
                current.save(update_fields=['retro_drive_key', 'publicado_retro'])
                old_games[game_key] = current
            else:
                category_name = ('Jogos de luta' if 'fighting' in parts else platform.nome)
                category_slug = 'retro-' + slugify(category_name)
                if category_slug not in categories:
                    categories[category_slug] = Categoria.objects.get_or_create(
                        slug=category_slug, defaults={'nome': f'{category_name} · Retro'}
                    )[0]
                new_games[game_key] = Jogo(titulo=parsed.title[:200], slug_retro=f'{title[:160] or "jogo"}-{key_for(game_key)[:12]}',
                                          plataforma=platform, gratuito=False, retro_drive_key=game_key,
                                          categoria=categories[category_slug])
        if not issue and any(f.tamanho == 0 for f, _, _ in members):
            issue = 'Arquivo vazio no Drive.'
        structurally_complete = not issue.startswith(('Partes ausentes', 'CUE sem', 'Arquivo vazio'))
        ready = structurally_complete and all(f.visibilidade_publica and f.pode_baixar and f.tamanho and
                                  (f.checksum or f.modificado) for f, _, _ in members)
        total = sum(f.tamanho for f, _, _ in members) if all(f.tamanho is not None for f, _, _ in members) else None
        if issue:
            activity['integridade_pendente'] += 1
        plans[version_key] = (game_key, file, parsed, signature, ready, total, issue, [f.drive_id for f, _, _ in members])
    Jogo.objects.bulk_create(new_games.values(), batch_size=500)
    old_games.update(new_games)
    if not error_list and complete_api:
        VersaoRetro.objects.filter(arquivos__raiz=report.raiz).exclude(chave__in=plans).update(
            disponivel=False, status='pending',
        )
    existing = {version.chave: version for version in VersaoRetro.objects.filter(chave__in=plans)}
    create, update, relink = [], [], {}
    for k, (game_key, file, parsed, sig, ready, total, issue, ids) in plans.items():
        old = existing.get(k)
        version = old or VersaoRetro(chave=k, jogo=old_games[game_key])
        if not old or old.assinatura != sig:
            relink[k] = ids
            version.status = 'pending'
            version.integridade_confirmada = False
        if not ready and version.status == 'approved':
            version.status = 'pending'
        version.nome_original, version.regiao, version.idioma, version.revisao = file.nome, parsed.region, parsed.language, parsed.revision
        version.formato, version.tamanho, version.disponivel, version.integridade, version.assinatura = parsed.format, total, bool(ready), issue, sig
        (update if old else create).append(version)
    VersaoRetro.objects.bulk_create(create, batch_size=500)
    VersaoRetro.objects.bulk_update(update, ['nome_original', 'regiao', 'idioma', 'revisao', 'formato', 'tamanho',
                                           'disponivel', 'integridade', 'integridade_confirmada', 'assinatura', 'status'],
                                   batch_size=500)
    if relink:
        ids_by_key = dict(VersaoRetro.objects.filter(chave__in=relink).values_list('chave', 'pk'))
        through = VersaoRetro.arquivos.through
        through.objects.filter(versaoretro_id__in=ids_by_key.values()).delete()
        through.objects.bulk_create([through(versaoretro_id=ids_by_key[key], arquivoretrodrive_id=drive_id)
                                     for key, ids in relink.items() for drive_id in ids], batch_size=500)
    activity['artes_sem_jogo'] = save_images(rows, old_games.values())
    activity.update(file.tipo for file, _, _ in rows)
    activity['jogos'] = len({plan[0] for plan in plans.values()})
    activity['versoes'] = len(plans)
    activity['plataformas'] = len({file.plataforma_id for file, _, _ in rows
                                  if file.tipo == 'game' and file.plataforma_id})
    activity['tamanho_conhecido'] = sum(file.tamanho or 0 for file, _, _ in rows)
    activity['sem_tamanho'] = sum(file.tamanho is None for file, _, _ in rows if file.tipo != 'folder')
    report.resumo, report.erros = dict(activity), error_list
    report.status = 'partial' if error_list else 'complete'
    report.fim = timezone.now()
    report.save(update_fields=['resumo', 'erros', 'status', 'fim'])
