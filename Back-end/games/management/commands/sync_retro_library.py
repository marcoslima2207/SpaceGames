import json
import os
from collections import deque
from pathlib import Path
from urllib.error import URLError

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from games.models import ImportacaoRetro
from games.retro_drive import DRIVE_ID, FOLDER, api_children, public_children
from games.retro_import import ROOTS, persist_inventory


class Command(BaseCommand):
    help = 'Inventaria o Drive Retro e sincroniza jogos, versões e artes pendentes de revisão.'

    def add_arguments(self, parser):
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument('--public-preview', action='store_true')
        mode.add_argument('--inventory', type=Path, help='Aproveita um inventário de metadados já coletado.')
        mode.add_argument('--run-queued', action='store_true', help='Processa uma solicitação do painel administrativo.')
        parser.add_argument('--apply', action='store_true', help='Aplica o inventário ao banco configurado.')

    def handle(self, *args, **options):
        root = os.getenv('RETRO_DRIVE_FOLDER_ID', '1RnZOBb9skavqEgfwhLOjj8pKTOhTUJWi')
        api_key = settings.GOOGLE_DRIVE_API_KEY
        token = os.getenv('RETRO_DRIVE_ACCESS_TOKEN', '').strip()
        inventory = options['inventory']
        public = options['public_preview']
        if not DRIVE_ID.fullmatch(root):
            raise CommandError('Defina um RETRO_DRIVE_FOLDER_ID válido.')
        if not (inventory or public or api_key or token):
            raise CommandError('Configure GOOGLE_DRIVE_API_KEY ou RETRO_DRIVE_ACCESS_TOKEN para consultar a API.')
        report = None
        if options['run_queued']:
            with transaction.atomic():
                report = ImportacaoRetro.objects.select_for_update().filter(raiz=root, status='queued').order_by('inicio').first()
                if report:
                    report.status = 'running'
                    report.save(update_fields=['status'])
            if not report:
                self.stdout.write('Fila vazia.')
                return
        elif options['apply']:
            report = ImportacaoRetro.objects.create(raiz=root)

        try:
            if inventory:
                snapshot = json.loads(inventory.read_text(encoding='utf-8-sig'))
                if snapshot['root'] != root:
                    raise CommandError('O inventário pertence a outra pasta.')
                # Salvar uma cópia de inventário nunca atesta permissões atuais.
                items = [{**item, 'permissions': [], 'capabilities': {}} for item in snapshot['all']]
                errors = snapshot['errors']
                scanned = snapshot['scanned']
            else:
                children = public_children if public else lambda folder: api_children(folder, api_key, token)
                items, errors, scanned = self.scan(root, children, public, report)
            if not items:
                raise CommandError('Nenhum item acessível para sincronizar.')
            if report:
                report.pastas_lidas = scanned
                report.arquivos_lidos = sum(item.get('mimeType') != FOLDER for item in items)
                report.save(update_fields=['pastas_lidas', 'arquivos_lidos'])
                persist_inventory(report, items, errors, complete_api=not (public or inventory))
                self.stdout.write(json.dumps(report.resumo, ensure_ascii=False, sort_keys=True))
            self.stdout.write(f'{scanned} pastas lidas; {len(items)} itens; {len(errors)} erros.')
        except (OSError, KeyError, ValueError, CommandError) as error:
            if report:
                report.status = 'failed'
                report.fim = timezone.now()
                report.erros = [{'error': str(error)[:300]}]
                report.save(update_fields=['status', 'fim', 'erros'])
            raise CommandError(str(error)) from error

    def scan(self, root, children, public, report):
        queue = deque([(root, ())])
        seen, rows, errors, folders, files = {root}, [], [], 0, 0
        while queue:
            folder, parts = queue.popleft()
            try:
                children_rows = list(children(folder))
            except (URLError, ValueError, OSError) as error:
                errors.append({'folder': '/'.join(parts), 'error': str(error)[:300]})
                continue
            folders += 1
            for item in children_rows:
                item_id, name = item.get('id', ''), item.get('name', '')
                if item_id in seen or not DRIVE_ID.fullmatch(item_id) or not name:
                    continue
                is_folder = item.get('mimeType') == FOLDER
                if not parts and is_folder and name.lower() not in ROOTS:
                    continue
                seen.add(item_id)
                rows.append({**item, 'parts': parts, 'public_listing': public})
                if is_folder:
                    queue.append((item_id, (*parts, name)))
                else:
                    files += 1
            if report:
                ImportacaoRetro.objects.filter(pk=report.pk).update(
                    pastas_lidas=folders, arquivos_lidos=files, erros=errors,
                )
        return rows, errors, folders
