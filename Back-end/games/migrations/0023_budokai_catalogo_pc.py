from django.db import migrations

from games.pc_catalog_batch import add_december_21_games


def publish_budokai(apps, schema_editor):
    connection = schema_editor.connection
    games = apps.get_model('games', 'Jogo').objects.using(connection.alias)
    if games.filter(plataforma__isnull=True).exists():
        add_december_21_games(apps, connection)


class Migration(migrations.Migration):
    dependencies = [('games', '0022_catalogo_dezembro_21')]
    operations = [migrations.RunPython(publish_budokai, migrations.RunPython.noop)]
