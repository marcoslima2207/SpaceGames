from io import BytesIO, StringIO
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth.models import User
from django.core import mail
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from PIL import Image
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from .models import AccountAvatar, ArquivoRetroDrive, Biblioteca, DownloadRegistro, Jogo, Plataforma


class SharedAccountTests(APITestCase):
    password = 'Aboard-Stellar-51!'

    def setUp(self):
        self.user = User.objects.create_user('piloto', email='piloto@example.test', password=self.password)
        self.other = User.objects.create_user('outra-conta')
        self.platform = Plataforma.objects.get(slug='super-nintendo')
        self.pc = Jogo.objects.create(titulo='PC test', gratuito=True)
        self.retro = Jogo.objects.create(
            titulo='Retro test', gratuito=True, plataforma=self.platform, slug_retro='retro-test',
            publicado_retro=True, licenca='CC0', link_download='https://drive.google.com/file/d/test/view',
        )
        self.draft = Jogo.objects.create(
            titulo='Draft test', gratuito=True, plataforma=self.platform, slug_retro='draft-test', publicado_retro=True,
        )

    def login(self):
        response = self.client.post('/api/token/', {'username': self.user.username, 'password': self.password})
        self.assertEqual(response.status_code, 200)
        self.client.credentials(HTTP_AUTHORIZATION=f'Bearer {response.data["access"]}')
        return response.data

    def test_catalogs_and_collections_share_one_existing_account(self):
        self.login()
        for game in (self.pc, self.retro):
            self.assertEqual(self.client.post(f'/api/jogos/{game.pk}/favorito/').status_code, 200)
            self.assertEqual(self.client.post(f'/api/jogos/{game.pk}/gratuito/').status_code, 200)
        self.assertEqual(self.client.get('/api/jogos/').data[0]['id'], self.pc.pk)
        self.assertEqual([game['id'] for game in self.client.get('/api/pc/games/').data], [self.pc.pk])
        self.assertEqual([game['id'] for game in self.client.get('/api/retro/games/').data], [self.retro.pk])
        self.assertEqual(self.client.get('/api/retro/games/draft-test/').status_code, 404)
        self.assertEqual(self.client.post(f'/api/jogos/{self.draft.pk}/favorito/').status_code, 404)
        profile = self.client.get('/api/auth/me/').data
        self.assertEqual({game['id'] for game in profile['biblioteca']}, {self.pc.pk, self.retro.pk})
        self.assertEqual(profile['user']['email'], self.user.email)
        self.assertEqual(len(profile['activities']), 4)
        self.assertGreater(profile['progress']['xp'], 0)
        self.assertEqual([game['id'] for game in self.client.get('/api/favorites/?area=pc').data], [self.pc.pk])
        self.assertEqual([game['id'] for game in self.client.get('/api/favorites/?area=retro&platform=super-nintendo').data], [self.retro.pk])
        self.assertEqual(User.objects.count(), 2)

    @override_settings(RETRO_DOWNLOADS_ENABLED=True)
    def test_downloads_record_attachments_only_and_filter_by_owner_area_console_and_date(self):
        self.login()
        with TemporaryDirectory() as media, override_settings(MEDIA_ROOT=media):
            for game in (self.pc, self.retro):
                game.arquivo_instalacao.save('test.zip', SimpleUploadedFile('test.zip', b'game'))
                Biblioteca.objects.create(usuario=self.user, jogo=game)
                ticket = self.client.post(f'/api/jogos/{game.pk}/download/')
                self.assertEqual(ticket.status_code, 200)
                self.assertFalse(self.user.downloads.filter(jogo=game).exists())
                response = self.client.get(ticket.data['path'])
                self.assertEqual(response.status_code, 200)
                self.assertEqual(b''.join(response.streaming_content), b'game')
                response.close()
        DownloadRegistro.objects.create(usuario=self.other, jogo=self.retro, titulo=self.retro.titulo, area='retro',
                                         plataforma=self.platform)
        self.assertEqual(self.client.get('/api/auth/me/').data['total_downloads'], 2)
        self.assertEqual(self.client.get('/api/downloads/').data['count'], 2)
        day = timezone.localdate().isoformat()
        retro = self.client.get(f'/api/downloads/?area=retro&platform=super-nintendo&date={day}').data
        self.assertEqual([record['game_id'] for record in retro['results']], [self.retro.pk])
        self.assertEqual(self.client.get('/api/downloads/?date=2024-02-31').status_code, 400)

    def test_profile_banner_and_bio_survive_photo_removal(self):
        self.login()
        image = BytesIO()
        Image.new('RGB', (12, 6), '#7f52e4').save(image, format='PNG')
        payload = image.getvalue()
        response = self.client.patch('/api/auth/me/', {
            'bio': 'Jogador de PC e consoles', 'banner': SimpleUploadedFile('banner.png', payload),
            'avatar': SimpleUploadedFile('avatar.png', payload),
        }, format='multipart')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['user']['banner_url'].startswith('data:image/webp;base64,'))
        after = self.client.patch('/api/auth/me/', {'remove_avatar': True}, format='json')
        self.assertEqual(after.data['user']['bio'], 'Jogador de PC e consoles')
        self.assertIsNone(after.data['user']['avatar_url'])
        self.assertIsNotNone(after.data['user']['banner_url'])

    def test_refresh_logout_and_password_change_cover_existing_tokens(self):
        legacy = RefreshToken.for_user(self.user)
        tokens = self.login()
        self.assertEqual(self.client.post('/api/token/refresh/', {'refresh': str(legacy)}).status_code, 200)
        self.assertEqual(self.client.post('/api/auth/logout/', {'refresh': tokens['refresh']}).status_code, 204)
        self.assertEqual(self.client.post('/api/token/refresh/', {'refresh': tokens['refresh']}).status_code, 401)
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)
        self.login()
        new_password = 'Another-Celestial-24!'
        self.assertEqual(self.client.post('/api/auth/password/', {
            'old_password': self.password, 'new_password1': new_password, 'new_password2': new_password,
        }).status_code, 204)
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 401)
        self.assertEqual(self.client.post('/api/token/refresh/', {'refresh': str(legacy)}).status_code, 401)
        self.password = new_password
        self.login()

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_password_reset_uses_same_existing_user(self):
        self.login()
        self.client.credentials()
        response = self.client.post('/password-reset/', {'email': self.user.email})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(len(mail.outbox), 1)
        reset = next(line for line in mail.outbox[0].body.splitlines() if '/reset/' in line)
        redirect = self.client.get(reset)
        new_password = 'Orange-Moonlight-64!'
        response = self.client.post(redirect.url, {'new_password1': new_password, 'new_password2': new_password})
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(new_password))
        self.assertIsNotNone(AccountAvatar.objects.get(user=self.user).password_changed_at)

    @override_settings(GOOGLE_DRIVE_API_KEY='testing')
    @patch('games.management.commands.sync_retro_library.api_children')
    def test_drive_import_is_a_dry_run_then_a_draft_and_is_idempotent(self, children):
        def folder(id, title):
            return {'id': id, 'name': title, 'mimeType': 'application/vnd.google-apps.folder'}

        def child(id, title, size='12'):
            return {'id': id, 'name': title, 'mimeType': 'application/zip', 'size': size, 'md5Checksum': 'a'*32,
                    'capabilities': {'canDownload': True}}

        children.side_effect = lambda id, key, token: {
            'test-root': [folder('games', 'games'), folder('bios', 'system')],
            'games': [folder('snes', 'SNES')],
            'snes': [child('one', 'Game.zip'), child('two', 'Z Duplicate.zip'), child('zero', 'Empty.zip', '0')],
            'bios': [child('firmware', 'BIOS.zip')],
        }[id]
        with patch.dict('os.environ', {'RETRO_DRIVE_FOLDER_ID': 'test-root'}):
            call_command('sync_retro_drive', stdout=StringIO(), stderr=StringIO())
            self.assertFalse(Jogo.objects.filter(retro_drive_key__isnull=False).exists())
            for _ in range(2):
                call_command('sync_retro_drive', apply=True, stdout=StringIO(), stderr=StringIO())
        self.assertEqual(Jogo.objects.filter(retro_drive_key='super-nintendo:game').count(), 1)
        self.assertEqual(ArquivoRetroDrive.objects.get(pk='firmware').tipo, 'bios')
        imported = Jogo.objects.get(retro_drive_key='super-nintendo:game')
        self.assertFalse(imported.publicado_retro)
        self.assertEqual(imported.plataforma, self.platform)
