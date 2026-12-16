from django.db import migrations, models

VERSION_KEY = '12ababd3c962c9b92f19ee5ee0c2b0ed72f2686984fdb342f7772c901de01415'
VERIFIED_ZIP = 'https://drive.google.com/file/d/1uktci_ZrrrliV2pYC6BuT0chPMKU9NOx/view'


def use_drive_package(apps, schema_editor):
    apps.get_model('games', 'VersaoRetro').objects.using(schema_editor.connection.alias).filter(
        chave=VERSION_KEY, jogo__retro_drive_key='game-boy-color:tobu_tobu_girl_deluxe',
        pacote_verificado='tobu-tobu-girl-deluxe.zip',
    ).update(pacote_drive_url=VERIFIED_ZIP)


class Migration(migrations.Migration):
    dependencies = [('games', '0018_publica_tobu_revisado')]
    operations = [
        migrations.AddField('versaoretro', 'pacote_drive_url', models.URLField(blank=True, editable=False)),
        migrations.RunPython(use_drive_package, migrations.RunPython.noop),
    ]
