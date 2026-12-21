import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.apps import apps
from django.conf import settings
from django.core.management import BaseCommand, call_command
from django.db import connection, transaction

from games.models import Categoria, Jogo
from games.pc_catalog_batch import add_december_pc_games, add_december_21_games, add_pizzeria_batch


class Command(BaseCommand):
    help = 'Carrega o catálogo inicial somente quando o banco ainda está vazio.'

    @transaction.atomic
    def handle(self, *args, **options):
        if Jogo.objects.exists() or Categoria.objects.exists():
            self.stdout.write('O catálogo já existe. Dados preservados.')
            return

        fixture = settings.BASE_DIR / 'games' / 'fixtures' / 'initial_data.json'
        catalog = json.loads(fixture.read_text(encoding='utf-8-sig'))
        for record in catalog:
            fields = record['fields']
            if 'categoria_id' in fields:
                fields['categoria'] = fields.pop('categoria_id')

        with TemporaryDirectory() as temporary_directory:
            normalized_fixture = Path(temporary_directory) / 'catalog.json'
            normalized_fixture.write_text(json.dumps(catalog), encoding='utf-8')
            call_command('loaddata', str(normalized_fixture), verbosity=options['verbosity'])
        add_december_pc_games(apps, connection)
        add_december_21_games(apps, connection)
        add_pizzeria_batch(apps, connection)
