from django.db import migrations

from games.pc_catalog_batch import add_december_pc_games


def publish_pc_batch(apps, schema_editor):
    connection = schema_editor.connection
    games = apps.get_model('games', 'Jogo').objects.using(connection.alias)
    if games.filter(plataforma__isnull=True).exists():
        add_december_pc_games(apps, connection)


class Migration(migrations.Migration):
    dependencies = [('games', '0020_corrige_descricao_jogos_pc')]
    operations = [migrations.RunPython(publish_pc_batch, migrations.RunPython.noop)]
