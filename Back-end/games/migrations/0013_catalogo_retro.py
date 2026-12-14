from django.db import migrations


PLATFORMS = (
    ('playstation-1', 'PlayStation 1'), ('playstation-2', 'PlayStation 2'), ('psp', 'PlayStation Portable'),
    ('nintendo-ds', 'Nintendo DS'), ('nintendo-3ds', 'Nintendo 3DS'), ('nintendo-64', 'Nintendo 64'),
    ('game-boy', 'Game Boy'), ('game-boy-color', 'Game Boy Color'), ('game-boy-advance', 'Game Boy Advance'),
    ('super-nintendo', 'Super Nintendo'), ('nes', 'Nintendo NES'), ('mega-drive', 'Mega Drive'),
    ('master-system', 'Master System'), ('game-gear', 'Game Gear'), ('dreamcast', 'Dreamcast'),
    ('atari-2600', 'Atari 2600'), ('neo-geo', 'Neo Geo'), ('neo-geo-pocket-color', 'Neo Geo Pocket Color'),
    ('arcade', 'Arcade'), ('mame', 'MAME'), ('cps1', 'CPS1'), ('cps2', 'CPS2'), ('cps3', 'CPS3'),
    ('pc-engine', 'PC Engine'), ('wonderswan', 'WonderSwan'), ('gamecube', 'GameCube'), ('wii', 'Wii')
)

EMULATORS = (
    ('RetroArch', 'https://www.retroarch.com/', 'https://docs.libretro.com/',
     'Windows, macOS, Linux, Android e iOS', ('nes', 'nintendo-64', 'mega-drive', 'master-system', 'game-gear',
      'atari-2600', 'neo-geo', 'neo-geo-pocket-color', 'pc-engine', 'wonderswan', 'arcade', 'cps1', 'cps2', 'cps3')),
    ('PPSSPP', 'https://www.ppsspp.org/', 'https://www.ppsspp.org/docs/',
     'Windows, macOS, Linux, Android e iOS', ('psp',)),
    ('DuckStation', 'https://www.duckstation.org/', 'https://github.com/stenzek/duckstation#readme',
     'Windows, macOS, Linux e Android', ('playstation-1',)),
    ('PCSX2', 'https://pcsx2.net/', 'https://pcsx2.net/docs/',
     'Windows, macOS e Linux', ('playstation-2',)),
    ('Dolphin', 'https://dolphin-emu.org/', 'https://dolphin-emu.org/docs/guides/',
     'Windows, macOS, Linux e Android', ('gamecube', 'wii')),
    ('melonDS', 'https://melonds.kuribo64.net/', 'https://melonds.kuribo64.net/faq.php',
     'Windows, macOS e Linux', ('nintendo-ds',)),
    ('mGBA', 'https://mgba.io/', 'https://mgba.io/faq.html',
     'Windows, macOS e Linux', ('game-boy', 'game-boy-color', 'game-boy-advance')),
    ('Snes9x', 'https://www.snes9x.com/', 'https://github.com/snes9xgit/snes9x',
     'Windows, macOS e Linux', ('super-nintendo',)),
    ('MAME', 'https://www.mamedev.org/', 'https://docs.mamedev.org/',
     'Windows, macOS e Linux', ('arcade', 'mame', 'neo-geo', 'cps1', 'cps2', 'cps3')),
    ('Flycast', 'https://github.com/flyinghead/flycast', 'https://github.com/flyinghead/flycast/wiki',
     'Windows, macOS, Linux e Android', ('dreamcast',)),
)


def seed_catalog(apps, schema_editor):
    platform_model = apps.get_model('games', 'Plataforma')
    emulator_model = apps.get_model('games', 'Emulador')
    database = schema_editor.connection.alias
    platforms = {
        slug: platform_model.objects.using(database).get_or_create(
            slug=slug, defaults={'nome': name, 'descricao': f'Jogos de {name} no catálogo Retro.'}
        )[0] for slug, name in PLATFORMS
    }
    for name, site, guide, systems, slugs in EMULATORS:
        emulator, created = emulator_model.objects.using(database).get_or_create(
            nome=name, defaults={'site': site, 'guia': guide, 'sistemas': systems}
        )
        if created:
            emulator.plataformas.add(*(platforms[slug] for slug in slugs))


class Migration(migrations.Migration):
    dependencies = [('games', '0012_plataforma_perfil_downloads')]
    operations = [migrations.RunPython(seed_catalog, migrations.RunPython.noop)]
