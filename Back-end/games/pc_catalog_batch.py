import json
from pathlib import Path

from django.core.management.color import no_style


def add_december_pc_games(apps, connection):
    _add_pc_games(apps, connection, 'pc-december-2026.json')


def add_december_21_games(apps, connection):
    _add_pc_games(apps, connection, 'pc-december-21.json')


def add_pizzeria_batch(apps, connection):
    _add_pc_games(apps, connection, 'pc-pizzeria-batch.json')


def _add_pc_games(apps, connection, filename):
    game_model = apps.get_model('games', 'Jogo')
    games = game_model.objects.using(connection.alias)
    categories = apps.get_model('games', 'Categoria').objects.using(connection.alias)
    names = {
        'acao': 'Ação', 'aventura': 'Aventura', 'corrida': 'Corrida', 'estrategia': 'Estratégia',
        'indie': 'Indie', 'luta': 'Luta', 'musica': 'Música', 'plataforma': 'Plataforma',
        'terror': 'Terror', 'tiro-fps': 'Tiro (FPS)',
    }
    names['rpg'] = 'RPG'
    manifest = Path(__file__).with_name('fixtures') / filename
    for entry in json.loads(manifest.read_text(encoding='utf-8')):
        if games.filter(plataforma__isnull=True, titulo__iexact=entry['title']).exists():
            continue
        category, _ = categories.get_or_create(slug=entry['genre'], defaults={'nome': names[entry['genre']]})
        games.create(
            pk=entry.get('id'), titulo=entry['title'], descricao=entry['description'],
            categoria=category, gratuito=True, tamanho_bytes=entry['bytes'],
            link_download=(
                f"https://drive.google.com/file/d/{entry['driveId']}/view" if entry['driveId'] else None
            ),
        )
    with connection.cursor() as cursor:
        for statement in connection.ops.sequence_reset_sql(no_style(), [game_model]):
            cursor.execute(statement)
