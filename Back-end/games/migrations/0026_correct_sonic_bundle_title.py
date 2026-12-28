from django.db import migrations


def correct_title(apps, schema_editor):
    Jogo = apps.get_model('games', 'Jogo')
    Jogo.objects.using(schema_editor.connection.alias).filter(
        titulo='Sonic the Hedgehog 1e 2',
    ).update(titulo='Sonic the Hedgehog 1 & 2')


class Migration(migrations.Migration):
    dependencies = [('games', '0025_pizzeria_batch')]

    operations = [
        migrations.RunPython(correct_title, migrations.RunPython.noop),
    ]
