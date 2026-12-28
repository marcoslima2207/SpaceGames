from django.http import HttpResponse
from base64 import b64decode
from datetime import date
from io import BytesIO
from email.message import Message
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image
from django.db import IntegrityError
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import Biblioteca, Carrinho, Jogo
from .progression import award_xp
from .services import checkout_demo


class CatalogImageTests(TestCase):
    def test_seeded_catalog_has_all_25_covers_in_the_repository(self):
        from pathlib import Path
        from django.conf import settings
        from django.core.management import call_command
        from PIL import Image

        call_command('seed_catalog', verbosity=0)
        original_catalog = Jogo.objects.filter(pk__range=(1, 25))
        self.assertEqual(original_catalog.count(), 25)
        for game in original_catalog:
            with self.subTest(game=game.titulo):
                self.assertTrue(game.imagem)
                self.assertFalse(game.imagem_url)
                self.assertTrue(game.get_imagem_url().startswith(settings.MEDIA_URL))
                path = Path(game.imagem.path)
                self.assertTrue(path.is_file())
                with Image.open(path) as cover:
                    cover.verify()

    def test_missing_cover_has_an_available_local_fallback(self):
        from django.contrib.staticfiles import finders

        game = Jogo(titulo='Missing image')
        self.assertEqual(game.get_imagem_url(), '/static/img/default_game.svg')
        self.assertIsNotNone(finders.find('img/default_game.svg'))
        self.assertIsNotNone(finders.find('img/rocket.gif'))

    def test_cover_migration_updates_legacy_urls_and_preserves_custom_images(self):
        from importlib import import_module
        from types import SimpleNamespace
        from django.apps import apps
        from django.db import connection

        migration = import_module('games.migrations.0009_bundle_catalog_covers')
        old, custom = migration.COVERS[:2]
        legacy = Jogo.objects.create(pk=old['pk'], titulo='Legacy', imagem=None, imagem_url=old['url'])
        edited = Jogo.objects.create(
            pk=custom['pk'], titulo='Custom', imagem='jogos/custom.jpg', imagem_url=custom['url'],
        )
        editor = SimpleNamespace(connection=connection)
        migration.use_bundled_covers(apps, editor)
        migration.use_bundled_covers(apps, editor)
        legacy.refresh_from_db()
        edited.refresh_from_db()
        self.assertEqual(legacy.imagem.name, old['file'])
        self.assertIsNone(legacy.imagem_url)
        self.assertEqual(edited.imagem.name, 'jogos/custom.jpg')
        self.assertEqual(edited.imagem_url, custom['url'])


class PcCatalogQualityTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.game = Jogo.objects.create(titulo='Unrated game', avaliacao='5.0')

    def test_catalog_uses_community_reviews_and_hides_empty_rating(self):
        from .models import Avaliacao

        rated = Jogo.objects.create(titulo='Rated game', avaliacao='0.0')
        users = [User.objects.create_user(f'rater-{index}') for index in range(3)]
        for user, note in zip(users, (4, 5, 3)):
            Avaliacao.objects.create(usuario=user, jogo=rated, nota=note)

        response = self.client.get('/api/pc/games/')
        self.assertEqual(response.status_code, 200)
        games = {item['id']: item for item in response.data}
        self.assertEqual(games[self.game.pk]['avaliacoes_count'], 0)
        self.assertIsNone(games[self.game.pk]['nota_media_comunidade'])
        self.assertEqual(games[rated.pk]['avaliacoes_count'], 3)
        self.assertEqual(float(games[rated.pk]['nota_media_comunidade']), 4.0)

    def test_catalog_only_marks_existing_local_downloads_available(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        from tempfile import TemporaryDirectory
        from django.test import override_settings

        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            response = self.client.get('/api/pc/games/')
            item = next(game for game in response.data if game['id'] == self.game.pk)
            self.assertFalse(item['download_disponivel'])
            self.assertEqual(item['download_status'], 'unavailable')

            self.game.arquivo_instalacao.save('installer.zip', SimpleUploadedFile('installer.zip', b'valid'))
            response = self.client.get('/api/pc/games/')
            item = next(game for game in response.data if game['id'] == self.game.pk)
            self.assertTrue(item['download_disponivel'])
            self.assertEqual(item['download_status'], 'verified')


class AccountSecurityTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user('owner', password='Test-password!83')
        cls.other = User.objects.create_user('other', password='Test-password!84')
        cls.game = Jogo.objects.create(
            titulo='Protected game', preco='10.00',
            link_download='https://drive.google.com/file/d/public-test-id/view?resourcekey=test-key',
        )

    def setUp(self):
        self.client = APIClient()

    def register(self, **changes):
        payload = {
            'username': 'new-player', 'email': 'player@example.com',
            'password': 'Distinct-passphrase!84',
            'password_confirm': 'Distinct-passphrase!84',
        }
        payload.update(changes)
        return self.client.post('/api/auth/register/', payload, format='json')

    def test_registration_validates_password_email_and_confirmation(self):
        cases = [
            {'password': 'a', 'password_confirm': 'a'},
            {'email': 'invalid'},
            {'password_confirm': 'another-password'},
            {'username': 'invalid name!'},
            {'email': None},
        ]
        for changes in cases:
            with self.subTest(changes=changes):
                self.assertEqual(self.register(**changes).status_code, 400)
                self.assertFalse(User.objects.filter(username='new-player').exists())

    def test_valid_registration_returns_tokens_and_hashes_password(self):
        response = self.register()
        self.assertEqual(response.status_code, 201)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertTrue(User.objects.get(username='new-player').check_password('Distinct-passphrase!84'))
        self.assertEqual(self.register().status_code, 400)

    def test_existing_api_clients_can_register_without_confirmation_field(self):
        payload = {
            'username': 'api-player', 'email': 'api@example.com',
            'password': 'Distinct-passphrase!85',
        }
        self.assertEqual(self.client.post('/api/auth/register/', payload).status_code, 201)

    def test_login_accepts_username_and_unique_email(self):
        self.owner.email = 'Owner@example.com'
        self.owner.save(update_fields=['email'])

        for identifier in ('owner', ' owner@EXAMPLE.com '):
            with self.subTest(identifier=identifier):
                response = self.client.post('/api/token/', {
                    'username': identifier, 'password': 'Test-password!83',
                }, format='json')
                self.assertEqual(response.status_code, 200)
                self.assertIn('access', response.data)

        self.other.email = self.owner.email
        self.other.save(update_fields=['email'])
        response = self.client.post('/api/token/', {
            'username': self.owner.email, 'password': 'Test-password!83',
        }, format='json')
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data['detail'], 'Usuário, e-mail ou senha inválidos.')

    def test_catalog_and_account_do_not_expose_download_locations(self):
        for path in ('/api/jogos/', f'/api/jogos/{self.game.pk}/'):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            game = response.data[0] if isinstance(response.data, list) else response.data
            self.assertTrue(game['download_disponivel'])
            self.assertEqual(game['download_status'], 'external')
            self.assertNotIn('link_download', game)
            self.assertNotIn('arquivo_instalacao', game)
        Biblioteca.objects.create(usuario=self.owner, jogo=self.game)
        self.client.force_authenticate(self.owner)
        game = self.client.get('/api/auth/me/').data['biblioteca'][0]
        self.assertNotIn('link_download', game)
        self.assertNotIn('arquivo_instalacao', game)

    def test_download_requires_authentication_and_library_ownership(self):
        path = f'/api/jogos/{self.game.pk}/download/'
        self.assertEqual(self.client.post(path).status_code, 401)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.post(path).status_code, 403)
        Biblioteca.objects.create(usuario=self.owner, jogo=self.game)
        self.client.force_authenticate(self.owner)
        response = self.client.post(path)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'path': response.json()['path']})
        self.assertTrue(response.json()['path'].startswith(path + 'arquivo/?ticket='))
        self.assertNotIn('drive.google.com', response.json()['path'])
        self.assertEqual(response['Cache-Control'], 'private, no-store')

    def test_download_accepts_jwt_and_refresh_token_can_renew_access(self):
        Biblioteca.objects.create(usuario=self.owner, jogo=self.game)
        tokens = self.client.post('/api/token/', {'username': 'owner', 'password': 'Test-password!83'}).data
        renewed = self.client.post('/api/token/refresh/', {'refresh': tokens['refresh']})
        self.assertEqual(renewed.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {renewed.data['access']}")
        self.assertEqual(self.client.post(f'/api/jogos/{self.game.pk}/download/').status_code, 200)

    def test_uploaded_installation_is_served_only_to_its_owner(self):
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            self.game.arquivo_instalacao.save('setup.bin', ContentFile(b'installer-content'))
            Biblioteca.objects.create(usuario=self.owner, jogo=self.game)
            self.client.force_authenticate(self.owner)
            path = f'/api/jogos/{self.game.pk}/download/'
            ticket = self.client.post(path).json()['path']
            self.client.force_authenticate(user=None)
            self.assertEqual(self.client.get(ticket + 'a').status_code, 403)
            response = self.client.get(ticket)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response['Content-Length'], '17')
            self.assertEqual(b''.join(response.streaming_content), b'installer-content')
            self.assertIn('attachment;', response['Content-Disposition'])
            response.close()

    def test_missing_download_returns_not_found(self):
        self.game.link_download = ''
        self.game.save()
        Biblioteca.objects.create(usuario=self.owner, jogo=self.game)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.get(f'/api/jogos/{self.game.pk}/download/').status_code, 404)

    def test_legacy_download_still_checks_library_membership(self):
        self.client.force_login(self.other)
        path = f'/download/{self.game.pk}/'
        self.assertEqual(self.client.get(path).status_code, 403)
        self.client.force_login(self.owner)
        Biblioteca.objects.create(usuario=self.owner, jogo=self.game)
        with TemporaryDirectory() as directory, override_settings(MEDIA_ROOT=directory):
            self.game.arquivo_instalacao.save('demo.zip', ContentFile(b'demo'))
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(b''.join(response.streaming_content), b'demo')
            self.assertNotIn('Location', response)
            response.close()

    @override_settings(GOOGLE_DRIVE_API_KEY='')
    def test_public_drive_attachment_is_streamed_as_a_site_download(self):
        upstream = BytesIO(b'installation file')
        upstream.status = 200
        upstream.headers = Message()
        upstream.headers['Content-Type'] = 'application/zip'
        upstream.headers['Content-Disposition'] = 'attachment; filename="demo.zip"'
        upstream.headers['Content-Length'] = '17'
        Biblioteca.objects.create(usuario=self.owner, jogo=self.game)
        self.client.force_authenticate(self.owner)
        path = self.client.post(f'/api/jogos/{self.game.pk}/download/').json()['path']
        self.client.force_authenticate(user=None)
        with patch('games.drive_download.build_opener') as opener:
            opener.return_value.open.return_value = upstream
            response = self.client.get(path)
            outgoing = opener.return_value.open.call_args.args[0].full_url
            self.assertEqual(outgoing, 'https://drive.google.com/uc?id=public-test-id&export=download&resourcekey=test-key')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Disposition'], 'attachment; filename="demo.zip"')
        self.assertNotIn('Location', response)
        self.assertEqual(b''.join(response.streaming_content), b'installation file')
        response.close()
        self.assertTrue(upstream.closed)

    @override_settings(GOOGLE_DRIVE_API_KEY='')
    def test_large_drive_file_requires_confirmation_before_streaming(self):
        def warning():
            upstream = BytesIO(b'''
                <form id="download-form" method="get" action="https://drive.usercontent.google.com/download">
                  <input type="hidden" name="id" value="public-test-id">
                  <input type="hidden" name="export" value="download">
                  <input type="hidden" name="confirm" value="t">
                  <input type="hidden" name="uuid" value="drive-confirmation-token">
                </form>
            ''')
            upstream.status = 200
            upstream.headers = Message()
            upstream.headers['Content-Type'] = 'text/html'
            return upstream

        file = BytesIO(b'archive contents')
        file.status = 200
        file.headers = Message()
        file.headers['Content-Type'] = 'application/octet-stream'
        file.headers['Content-Disposition'] = 'attachment; filename="game.7z"'
        Biblioteca.objects.create(usuario=self.owner, jogo=self.game)
        self.client.force_authenticate(self.owner)
        path = self.client.post(f'/api/jogos/{self.game.pk}/download/').json()['path']
        self.client.force_authenticate(user=None)

        with patch('games.drive_download.build_opener') as opener:
            requests = opener.return_value.open
            requests.side_effect = [warning(), warning(), file]
            response = self.client.get(path)
            self.assertContains(response, 'Confirmar e baixar pelo SpaceGames')
            self.assertNotIn('Location', response)
            self.assertEqual(requests.call_count, 1)

            response = self.client.get(f'{path}&confirm_drive=1')
            self.assertEqual(response['Content-Disposition'], 'attachment; filename="game.7z"')
            self.assertEqual(b''.join(response.streaming_content), b'archive contents')
            response.close()
            self.assertEqual(
                requests.call_args.args[0].full_url,
                'https://drive.usercontent.google.com/download'
                '?id=public-test-id&export=download&confirm=t&uuid=drive-confirmation-token&resourcekey=test-key',
            )

    @override_settings(GOOGLE_DRIVE_API_KEY='')
    def test_download_confirmation_stays_in_the_angular_page(self):
        Biblioteca.objects.create(usuario=self.owner, jogo=self.game)
        self.client.force_authenticate(self.owner)
        endpoint = f'/api/jogos/{self.game.pk}/download/'

        response = self.client.post(endpoint, {'inline_confirmation': True}, format='json')
        self.assertEqual(response.json(), {'requires_confirmation': True})

        response = self.client.post(
            endpoint, {'inline_confirmation': True, 'drive_confirmed': True}, format='json',
        )
        self.client.force_authenticate(user=None)
        with patch('games.api_views.download_game') as download:
            download.return_value = HttpResponse()
            self.assertEqual(self.client.get(response.json()['path']).status_code, 200)
            self.assertTrue(download.call_args.kwargs['confirmed'])

    @override_settings(GOOGLE_DRIVE_API_KEY='')
    def test_drive_html_is_not_served_as_a_game(self):
        upstream = BytesIO(b'<html>Download unavailable</html>')
        upstream.status = 200
        upstream.headers = Message()
        upstream.headers['Content-Type'] = 'text/html'
        Biblioteca.objects.create(usuario=self.owner, jogo=self.game)
        self.client.force_authenticate(self.owner)
        with patch('games.drive_download.build_opener') as opener:
            opener.return_value.open.return_value = upstream
            response = self.client.get(f'/api/jogos/{self.game.pk}/download/')
        self.assertEqual(response.status_code, 404)
        self.assertTrue(upstream.closed)

    def test_checkout_requires_explicit_simulation_confirmation(self):
        self.client.force_authenticate(self.owner)
        Carrinho.objects.create(usuario=self.owner, jogo=self.game)
        path = '/api/carrinho/finalizar/'
        self.assertEqual(self.client.post(path).status_code, 400)
        self.assertEqual(self.client.post(path, {'confirm_simulation': 'true'}).status_code, 400)
        self.assertFalse(Biblioteca.objects.filter(usuario=self.owner).exists())
        response = self.client.post(path, {'confirm_simulation': True}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('Simulação', response.data['detail'])
        self.assertEqual(Biblioteca.objects.get(usuario=self.owner, jogo=self.game).preco_pago, 0)
        self.assertFalse(Carrinho.objects.filter(usuario=self.owner).exists())
        self.assertEqual(self.client.post(path, {'confirm_simulation': True}, format='json').status_code, 400)

    @override_settings(DEMO_CHECKOUT_ENABLED=False)
    def test_disabled_simulation_preserves_cart(self):
        self.client.force_authenticate(self.owner)
        Carrinho.objects.create(usuario=self.owner, jogo=self.game)
        response = self.client.post('/api/carrinho/finalizar/', {'confirm_simulation': True}, format='json')
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Carrinho.objects.filter(usuario=self.owner).exists())
        self.assertFalse(Biblioteca.objects.filter(usuario=self.owner).exists())

    def test_legacy_checkout_cannot_bypass_confirmation(self):
        self.client.force_login(self.owner)
        Carrinho.objects.create(usuario=self.owner, jogo=self.game)
        self.client.post('/carrinho/finalizar/')
        self.assertFalse(Biblioteca.objects.filter(usuario=self.owner).exists())
        self.assertTrue(Carrinho.objects.filter(usuario=self.owner).exists())
        self.client.post('/carrinho/finalizar/', {'confirm_simulation': 'yes'})
        self.assertTrue(Biblioteca.objects.filter(usuario=self.owner).exists())

    def test_checkout_rolls_back_if_part_of_the_operation_fails(self):
        second = Jogo.objects.create(titulo='Second game', preco='20.00')
        Carrinho.objects.create(usuario=self.owner, jogo=self.game)
        Carrinho.objects.create(usuario=self.owner, jogo=second)
        create_entry = Biblioteca.objects.get_or_create
        calls = 0

        def fail_second_entry(**kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise IntegrityError('Simulated failure')
            return create_entry(**kwargs)

        with patch('games.services.Biblioteca.objects.get_or_create', side_effect=fail_second_entry):
            with self.assertRaises(IntegrityError):
                checkout_demo(self.owner)
        self.assertFalse(Biblioteca.objects.filter(usuario=self.owner).exists())
        self.assertEqual(Carrinho.objects.filter(usuario=self.owner).count(), 2)


class AccountProfileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('player')
        self.other = User.objects.create_user('another-player')
        self.client = APIClient()
        self.url = '/api/auth/me/'

    def test_profile_requires_login(self):
        self.assertEqual(self.client.patch(self.url, {'first_name': 'Novo nome'}).status_code, 401)

    def test_profile_updates_name_and_persists_normalized_avatar(self):
        self.client.force_authenticate(self.user)
        buffer = BytesIO()
        Image.new('RGB', (640, 320), 'blue').save(buffer, format='PNG')
        upload = SimpleUploadedFile('profile.png', buffer.getvalue(), content_type='image/png')
        response = self.client.patch(self.url, {'first_name': 'Novo nome', 'avatar': upload}, format='multipart')
        self.assertEqual(response.status_code, 200, response.data)
        account = self.client.get(self.url).data
        self.assertEqual(account['user']['first_name'], 'Novo nome')
        with Image.open(BytesIO(b64decode(account['user']['avatar_url'].split(',', 1)[1]))) as image:
            self.assertEqual((image.format, image.size), ('WEBP', (256, 128)))
        self.client.force_authenticate(self.other)
        self.assertIsNone(self.client.get(self.url).data['user']['avatar_url'])
        self.client.force_authenticate(self.user)
        removed = self.client.patch(self.url, {'remove_avatar': True}, format='json')
        self.assertIsNone(removed.data['user']['avatar_url'])

    def test_invalid_image_leaves_the_profile_unchanged(self):
        self.client.force_authenticate(self.user)
        upload = SimpleUploadedFile('profile.png', b'not an image', content_type='image/png')
        response = self.client.patch(self.url, {'first_name': 'Ignored', 'avatar': upload}, format='multipart')
        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, '')


class AccountProgressTests(TestCase):
    def setUp(self):
        self.player = User.objects.create_user('xp-player')
        self.other = User.objects.create_user('other-xp-player')
        self.game = Jogo.objects.create(titulo='Jogo de teste', gratuito=True)
        self.client = APIClient()
        self.client.force_authenticate(self.player)
        self.profile_url = '/api/auth/me/'
        self.mission_url = '/api/auth/mission/'
        self.game_url = f'/api/jogos/{self.game.pk}/'

    def test_activities_award_once_per_game_and_per_mission_day(self):
        mission = self.client.post(self.mission_url).data
        self.assertEqual(mission['xp'], 120)
        self.assertTrue(mission['mission_complete'])
        self.assertEqual(self.client.post(self.mission_url).data['xp'], 120)
        with patch('games.progression.timezone.localdate', return_value=date(2040, 1, 2)):
            self.assertEqual(self.client.post(self.mission_url).data['xp'], 240)

        for _ in range(3):
            self.assertEqual(self.client.post(self.game_url + 'favorito/').status_code, 200)
        for _ in range(2):
            self.assertEqual(self.client.post(self.game_url + 'gratuito/').status_code, 200)
        for rating in (4, 5):
            self.assertEqual(self.client.post(self.game_url + 'avaliacoes/', {'nota': rating}, format='json').status_code, 201)
        progress = self.client.get(self.profile_url).data['progress']
        self.assertEqual((progress['xp'], progress['level'], progress['xp_in_level']), (490, 2, 240))

    def test_equips_only_unlocked_avatars_and_keeps_uploaded_photo(self):
        locked = self.client.patch(self.profile_url, {'pilot_id': 'velocista', 'first_name': 'Ignored'}, format='json')
        self.assertEqual(locked.status_code, 400)
        self.assertEqual(self.client.get(self.profile_url).data['user']['first_name'], '')
        self.assertIsNone(self.client.get(self.profile_url).data['user']['pilot'])
        buffer = BytesIO()
        Image.new('RGB', (32, 32), 'purple').save(buffer, format='PNG')
        upload = SimpleUploadedFile('photo.png', buffer.getvalue(), content_type='image/png')
        photo = self.client.patch(self.profile_url, {'avatar': upload}, format='multipart').data['user']['avatar_url']
        for action, ref in (('library', 1), ('library', 2), ('library', 3), ('review', 1)):
            award_xp(self.player, action, ref)
        equipped = self.client.patch(self.profile_url, {'pilot_id': 'velocista'}, format='json')
        self.assertEqual(equipped.status_code, 200)
        self.assertEqual(equipped.data['user']['pilot']['id'], 'velocista')
        self.assertIsNone(equipped.data['user']['avatar_url'])
        self.assertEqual(len(equipped.data['pilots']), 80)

        self.client.force_authenticate(self.other)
        other = self.client.get(self.profile_url).data
        self.assertEqual(other['progress']['xp'], 0)
        self.assertIsNone(other['user']['pilot'])
        self.client.force_authenticate(self.player)
        self.assertEqual(self.client.get(self.profile_url).data['user']['pilot']['id'], 'velocista')
        removed = self.client.patch(self.profile_url, {'remove_avatar': True}, format='json')
        self.assertIsNone(removed.data['user']['pilot'])
        self.assertEqual(removed.data['user']['avatar_url'], photo)

    def test_pilots_unlock_one_per_level(self):
        catalog = self.client.get(self.profile_url).data['pilots']
        self.assertEqual([pilot['level'] for pilot in catalog], list(range(1, 81)))
        self.assertEqual(
            {(pilot['sheet'], pilot['slot']) for pilot in catalog},
            {(sheet, slot) for sheet in range(1, 11) for slot in range(8)},
        )
        pilots = {pilot['id']: pilot for pilot in catalog}
        self.assertEqual((pilots['dragao-de-cristal']['level'], pilots['dragao-de-cristal']['sheet']), (5, 4))
        self.assertEqual((pilots['princesa-de-rosa']['level'], pilots['princesa-de-rosa']['sheet']), (2, 5))

        for pilot_id in ('dragao-de-cristal', 'princesa-de-rosa'):
            response = self.client.patch(self.profile_url, {'pilot_id': pilot_id}, format='json')
            self.assertEqual(response.status_code, 400)

        for reference in range(2):
            award_xp(self.player, 'library', reference)
        response = self.client.patch(self.profile_url, {'pilot_id': 'princesa-de-rosa'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['user']['pilot']['id'], 'princesa-de-rosa')

        for reference in range(2, 6):
            award_xp(self.player, 'library', reference)
        self.assertEqual(self.client.get(self.profile_url).data['progress']['level'], 4)
        response = self.client.patch(self.profile_url, {'pilot_id': 'dragao-de-cristal'}, format='json')
        self.assertEqual(response.status_code, 400)

        award_xp(self.player, 'library', 6)
        response = self.client.patch(self.profile_url, {'pilot_id': 'dragao-de-cristal'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['user']['pilot']['id'], 'dragao-de-cristal')

    def test_visitor_cannot_claim_mission(self):
        self.client.force_authenticate(user=None)
        self.assertEqual(self.client.post(self.mission_url).status_code, 401)
