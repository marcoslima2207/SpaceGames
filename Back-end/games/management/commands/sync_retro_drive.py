import json
import os
import re
from collections import defaultdict
from pathlib import PurePosixPath
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils.text import slugify

from games.models import Jogo, Plataforma


FOLDER = 'application/vnd.google-apps.folder'
DRIVE_ID = re.compile(r'[A-Za-z0-9_-]{1,160}')
ROOTS = {'games', 'onlinegames', 'homegames'}
ALIASES = {
    'ps1': 'playstation-1', 'psx': 'playstation-1', 'ps2': 'playstation-2', 'nds': 'nintendo-ds',
    '3ds': 'nintendo-3ds', 'n64': 'nintendo-64', 'gb': 'game-boy', 'gbc': 'game-boy-color',
    'gba': 'game-boy-advance', 'snes': 'super-nintendo', 'sfc': 'super-nintendo',
    'genesis': 'mega-drive', 'megadrive': 'mega-drive', 'mastersystem': 'master-system',
    'gamegear': 'game-gear', 'a2600': 'atari-2600', 'neogeo': 'neo-geo', 'ngpc': 'neo-geo-pocket-color',
    'pce': 'pc-engine', 'ws': 'wonderswan', 'gc': 'gamecube',
}


def drive_children(folder_id, key):
    params = {
        'q': f"'{folder_id}' in parents and trashed = false",
        'pageSize': 1000, 'supportsAllDrives': 'true', 'includeItemsFromAllDrives': 'true',
        'fields': 'nextPageToken,incompleteSearch,files(id,name,mimeType,size,md5Checksum,resourceKey,capabilities(canDownload))',
    }
    while True:
        request = Request('https://www.googleapis.com/drive/v3/files?' + urlencode(params),
                          headers={'X-goog-api-key': key})
        with urlopen(request, timeout=20) as response:
            payload = json.load(response)
        if payload.get('incompleteSearch'):
            raise CommandError('O Drive retornou uma listagem incompleta. Tente novamente.')
        yield from payload.get('files', [])
        if not (token := payload.get('nextPageToken')):
            return
        params['pageToken'] = token


def walk(folder, key, parts=()):
    for item in drive_children(folder, key):
        item_id = item.get('id', '')
        if not DRIVE_ID.fullmatch(item_id):
            continue
        if item['mimeType'] == FOLDER:
            if len(parts) < 8:
                yield from walk(item_id, key, (*parts, item['name']))
        else:
            yield parts, item


def game_name(filename):
    stem = PurePosixPath(filename).stem
    return slugify(re.sub(r'\s*\([^)]*\)|\s*\[[^]]*\]', '', stem))


class Command(BaseCommand):
    help = 'Confere a pasta de jogos Retro ou sincroniza seus metadados como rascunhos.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true', help='Salva rascunhos no catálogo administrativo.')

    def handle(self, *args, **options):
        folder = os.getenv('RETRO_DRIVE_FOLDER_ID', '1RnZOBb9skavqEgfwhLOjj8pKTOhTUJWi')
        key = settings.GOOGLE_DRIVE_API_KEY
        if not key or not DRIVE_ID.fullmatch(folder):
            raise CommandError('Configure GOOGLE_DRIVE_API_KEY e um identificador RETRO_DRIVE_FOLDER_ID válido.')
        try:
            roots = {
                item['name'].lower(): item['id'] for item in drive_children(folder, key)
                if item['mimeType'] == FOLDER and DRIVE_ID.fullmatch(item['id'])
            }
            if not ROOTS.intersection(roots):
                raise CommandError('Nenhuma pasta de jogos encontrada na raiz configurada.')
            files = [(name, parts, item) for name, root in roots.items() if name in ROOTS | {'gamepictures'}
                     for parts, item in walk(root, key)]
        except (URLError, ValueError, OSError) as error:
            raise CommandError('Não foi possível ler a pasta do Drive com as permissões configuradas.') from error
        self.import_files(files, options['apply'])

    def import_files(self, files, apply):
        platforms = {platform.slug: platform for platform in Plataforma.objects.all()}
        formats = {value for value, _ in Jogo._meta.get_field('formato').choices}
        cover_files = defaultdict(list)
        game_files = []
        for root, parts, item in files:
            name = game_name(item['name'])
            slugs = [ALIASES.get(slugify(part), slugify(part)) for part in parts]
            platform = next((slug for slug in reversed(slugs) if slug in platforms), '')
            if root == 'gamepictures':
                if item['mimeType'] in {'image/jpeg', 'image/png', 'image/webp'}:
                    cover_files[(platform, name)].append(item['id'])
                continue
            fmt = PurePosixPath(item['name']).suffix[1:].upper()
            if fmt in formats:
                game_files.append((platform, name, fmt, (root, *parts), item))

        selected = []
        seen_hashes = set()
        seen_ids = set()
        matched_covers = set()
        siblings = defaultdict(list)
        known_hashes = Jogo.objects.exclude(arquivo_drive_md5='').values_list('arquivo_drive_md5', 'arquivo_drive_id')
        owners = dict(known_hashes)
        for _, _, fmt, parts, item in game_files:
            siblings[parts].append((fmt, PurePosixPath(item['name']).stem.casefold()))
        for platform, name, fmt, parts, item in sorted(game_files, key=lambda entry: entry[-1]['id']):
            item_id = item['id']
            size = item.get('size', '0')
            checksum = item.get('md5Checksum', '')
            resource_key = item.get('resourceKey', '')
            stem = PurePosixPath(item['name']).stem
            if not platform or not name or not size.isdecimal() or int(size) <= 0 or not (
                item.get('capabilities', {}).get('canDownload') and (not resource_key or DRIVE_ID.fullmatch(resource_key))
            ):
                self.stderr.write(f'Ignorado (plataforma, metadados ou permissão de download): {item["name"]}')
                continue
            if fmt == 'CUE' and not any(file_format == 'BIN' and file_stem.startswith(stem.casefold())
                                        for file_format, file_stem in siblings[parts]):
                self.stderr.write(f'Incompleto (CUE sem BIN correspondente): {item["name"]}')
                continue
            if item_id in seen_ids or (checksum and (checksum in seen_hashes or owners.get(checksum, item_id) != item_id)):
                self.stderr.write(f'Duplicado: {item["name"]}')
                continue
            seen_ids.add(item_id)
            if checksum:
                seen_hashes.add(checksum)
            cover_key = (platform, name) if (platform, name) in cover_files else ('', name)
            covers = cover_files.get(cover_key, [])
            image = ''
            if len(covers) == 1:
                matched_covers.add(cover_key)
                image = 'https://drive.google.com/thumbnail?' + urlencode({'id': covers[0], 'sz': 'w600'})
            link = f'https://drive.google.com/file/d/{item_id}/view'
            if resource_key:
                link += '?' + urlencode({'resourcekey': resource_key})
            selected.append((item_id, platforms[platform], stem, name, size, fmt, link, image, checksum))
        for key in cover_files.keys() - matched_covers:
            self.stderr.write(f'Capa sem associação única: {key[0] or "sem plataforma"}/{key[1]}')
        scanned_ids = {item['id'] for _, _, item in files}
        for record in Jogo.objects.filter(arquivo_drive_id__isnull=False).exclude(arquivo_drive_id__in=scanned_ids):
            self.stderr.write(f'Arquivo ausente na listagem. Revise o cadastro de {record.titulo}.')
        self.stdout.write(f'{len(selected)} arquivo(s) identificados. A licença precisa de revisão administrativa.')
        if apply:
            self.save_drafts(selected)

    @staticmethod
    @transaction.atomic
    def save_drafts(selected):
        for item_id, platform, title, name, size, fmt, link, image, checksum in selected:
            game, created = Jogo.objects.select_for_update().get_or_create(
                arquivo_drive_id=item_id,
                defaults={'titulo': title[:200], 'descricao': '', 'gratuito': True,
                          'slug_retro': f'{name[:110]}-{item_id}'[:200], 'plataforma': platform}
            )
            if not created and (
                not checksum or checksum != game.arquivo_drive_md5 or game.link_download != link
                or game.plataforma_id != platform.pk or game.tamanho_bytes != int(size)
            ):
                game.publicado_retro = False
            game.plataforma = platform
            game.arquivo_drive_md5 = checksum
            game.tamanho_bytes = int(size)
            game.formato = fmt
            game.link_download = link
            if image and not game.imagem_url:
                game.imagem_url = image
            game.save()
