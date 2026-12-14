from django.db import migrations


def add_emulators(apps, schema_editor):
    Emulator = apps.get_model('games', 'Emulador')
    Platform = apps.get_model('games', 'Plataforma')
    db = schema_editor.connection.alias
    records = [
        ('FinalBurn Neo', 'https://github.com/finalburnneo/FBNeo', 'https://github.com/finalburnneo/FBNeo/wiki',
         'Windows e Linux', ['arcade', 'neo-geo', 'cps1', 'cps2', 'cps3']),
        ('Mesen', 'https://github.com/SourMesen/Mesen2', 'https://www.mesen.ca/docs/',
         'Windows, macOS e Linux', ['nes', 'super-nintendo', 'gb', 'game-boy', 'game-boy-color', 'pc-engine']),
        ('SameBoy', 'https://sameboy.github.io/', 'https://sameboy.github.io/features/',
         'Windows e macOS; Linux via libretro', ['game-boy', 'game-boy-color']),
    ]
    for name, site, guide, systems, platforms in records:
        emulator, created = Emulator.objects.using(db).get_or_create(
            nome=name, defaults={'site': site, 'guia': guide, 'sistemas': systems},
        )
        if created:
            emulator.plataformas.add(*Platform.objects.using(db).filter(slug__in=platforms))


class Migration(migrations.Migration):
    dependencies = [('games', '0016_verificacao_integridade')]
    operations = [migrations.RunPython(add_emulators, migrations.RunPython.noop)]
