from django.db import migrations, models

SLUG = 'tobu_tobu_girl_deluxe-19a3559cd862'
KEY = 'game-boy-color:tobu_tobu_girl_deluxe'
ROM = '1ibUcsDxdnlA_Nx7llvo5y6DL09dITJmc'
SOURCE = 'https://tangramgames.itch.io/tobu-tobu-girl-deluxe'
ART = (
    'https://raw.githubusercontent.com/SimonLarsen/tobutobugirl-dx/'
    '4985d4d282aa43229f250ffa3b0d86998ebd55d3/data/bg/titlescreen_dx.png'
)
LICENSE = 'MIT (código) e CC BY 4.0 (recursos)'


def publish_verified_tobu(apps, schema_editor):
    db = schema_editor.connection.alias
    platform = apps.get_model('games', 'Plataforma').objects.using(db).get(slug='game-boy-color')
    game, _ = apps.get_model('games', 'Jogo').objects.using(db).update_or_create(
        retro_drive_key=KEY,
        defaults={
            'titulo': 'Tobu Tobu Girl Deluxe', 'slug_retro': SLUG, 'plataforma': platform,
            'gratuito': True, 'publicado_retro': True, 'licenca': LICENSE, 'imagem': '',
            'imagem_url': ART, 'desenvolvedor': 'Tangram Games', 'ano_lancamento': 2019,
            'formato': 'gbc', 'tamanho_bytes': 262144,
            'descricao': 'Jogo de plataforma para Game Boy e Game Boy Color criado pela Tangram Games.',
            'instrucoes': (
                'Extraia o ZIP e abra tobudx.gb em um emulador compatível. '
                'Trilha original de potato-tan. Arte da tela de título por Tangram Games, '
                'CC BY 4.0, sem alterações. O ZIP inclui os créditos e a licença MIT.'
            ),
        },
    )
    file, _ = apps.get_model('games', 'ArquivoRetroDrive').objects.using(db).update_or_create(
        drive_id=ROM,
        defaults={
            'raiz': '1RnZOBb9skavqEgfwhLOjj8pKTOhTUJWi', 'caminho': 'games/gbc',
            'nome': 'Tobu_Tobu_Girl_Deluxe.gbc', 'tipo': 'game', 'plataforma': platform,
            'presente': True, 'visibilidade_publica': True, 'pode_baixar': True,
            'tamanho': 262144, 'checksum': 'c48f26f5079ad1b411c78fbcb2738d67',
        },
    )
    version, _ = apps.get_model('games', 'VersaoRetro').objects.using(db).update_or_create(
        chave='12ababd3c962c9b92f19ee5ee0c2b0ed72f2686984fdb342f7772c901de01415',
        defaults={
            'jogo': game, 'nome_original': 'tobudx.gb', 'formato': 'gbc', 'tamanho': 262144,
            'status': 'approved', 'licenca': LICENSE, 'fonte_licenca': SOURCE,
            'disponivel': True, 'integridade_confirmada': True, 'download_liberado': True,
            'pacote_verificado': 'tobu-tobu-girl-deluxe.zip',
        },
    )
    version.arquivos.set([file])


def publish_on_existing_catalog(apps, schema_editor):
    games = apps.get_model('games', 'Jogo').objects.using(schema_editor.connection.alias)
    if games.filter(plataforma__isnull=True).exists():
        publish_verified_tobu(apps, schema_editor)


class Migration(migrations.Migration):
    dependencies = [('games', '0017_emuladores_retro')]
    operations = [
        migrations.AddField('versaoretro', 'download_liberado', models.BooleanField(default=False)),
        migrations.AddField('versaoretro', 'pacote_verificado', models.CharField(max_length=160, blank=True, editable=False)),
        migrations.RunPython(publish_on_existing_catalog, migrations.RunPython.noop),
    ]
