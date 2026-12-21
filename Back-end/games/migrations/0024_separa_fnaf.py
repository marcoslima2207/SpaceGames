from django.db import migrations

from games.pc_catalog_batch import add_december_21_games


def separate_games(apps, schema_editor):
    connection = schema_editor.connection
    games = apps.get_model('games', 'Jogo').objects.using(connection.alias)
    if games.filter(plataforma__isnull=True).exists():
        add_december_21_games(apps, connection)
        games.filter(plataforma__isnull=True, titulo="Five Nights at Freddy's").update(
            link_download='https://drive.google.com/file/d/1sGdAe6x07mHgLVi5Jqj-pZmRCgENh_vD/view',
            tamanho_bytes=231138132,
        )


class Migration(migrations.Migration):
    dependencies = [('games', '0023_budokai_catalogo_pc')]
    operations = [migrations.RunPython(separate_games, migrations.RunPython.noop)]
