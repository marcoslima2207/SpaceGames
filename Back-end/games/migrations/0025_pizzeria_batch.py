from django.db import migrations

from games.pc_catalog_batch import add_pizzeria_batch


def publish(apps, schema_editor):
    connection = schema_editor.connection
    if apps.get_model('games', 'Jogo').objects.using(connection.alias).filter(plataforma__isnull=True).exists():
        add_pizzeria_batch(apps, connection)


class Migration(migrations.Migration):
    dependencies = [('games', '0024_separa_fnaf')]
    operations = [migrations.RunPython(publish, migrations.RunPython.noop)]
