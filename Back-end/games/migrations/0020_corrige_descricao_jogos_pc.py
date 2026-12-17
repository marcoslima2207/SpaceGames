from django.db import migrations


def fix_pc_descriptions(apps, schema_editor):
    games = apps.get_model('games', 'Jogo').objects.using(schema_editor.connection.alias)
    changed = []
    for game in games.filter(plataforma__isnull=True, descricao__contains='├').only('descricao').iterator():
        # The original catalog stored UTF-8 bytes decoded as CP850.
        try:
            description = game.descricao.encode('cp850').decode('utf-8')
        except UnicodeError:
            continue
        if description != game.descricao:
            game.descricao = description
            changed.append(game)
    if changed:
        games.bulk_update(changed, ['descricao'])


class Migration(migrations.Migration):
    dependencies = [('games', '0019_tobu_pacote_drive')]
    operations = [migrations.RunPython(fix_pc_descriptions, migrations.RunPython.noop)]
