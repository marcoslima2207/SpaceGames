from unittest.mock import patch

from django.contrib.auth.models import User
from django.http import FileResponse
from django.test import TestCase, override_settings
from hashlib import sha256
from io import BytesIO
from zipfile import ZipFile
from rest_framework.test import APIClient

from .models import (
    ArquivoRetroDrive, ArteRetroDrive, Biblioteca, DownloadRegistro, ImportacaoRetro, Jogo, VersaoRetro,
)
from .retro_drive import PublicFolder, api_children
from .retro_import import parse_filename, persist_inventory


class RetroImportTest(TestCase):
    root = 'test-folder'

    @override_settings(RETRO_SHOWCASE_ENABLED=True, RETRO_DOWNLOADS_ENABLED=False)
    def test_public_showcase_lists_and_filters_metadata_without_downloads(self):
        client = APIClient()
        response = client.get('/api/retro/games/', {'page': 1, 'q': 'Super Mario All-Stars', 'platform': 'super-nintendo'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data['showcase'])
        game = response.data['results'][0]
        self.assertTrue(game['showcase_only'])
        self.assertFalse(game['download_disponivel'])
        self.assertLess(game['id'], 0)
        self.assertTrue(game['imagem_url_publica'].startswith('https://drive.google.com/thumbnail?'))
        self.assertNotIn('link_download', game)
        self.assertNotIn('versoes', game)
        detail = client.get(f"/api/retro/games/{game['slug_retro']}/")
        self.assertEqual(detail.data, game)
        user = User.objects.create_user('showcase-player')
        client.force_authenticate(user=user)
        self.assertEqual(client.post(f"/api/jogos/{game['id']}/download/").status_code, 404)

    @override_settings(DEBUG=True, RETRO_LOCAL_PREVIEW=True, ALLOWED_HOSTS=['localhost', 'testserver'])
    def test_drafts_and_unapproved_covers_are_visible_only_in_loopback_preview(self):
        self.audit([
            self.item('demo', 'Preview Demo.sfc'),
            self.item('cover', 'Preview Demo.png', mimeType='image/png'),
        ])
        client = APIClient()
        path = '/api/retro/games/?page=1'
        self.assertEqual(client.get(path).data['count'], 0)
        self.assertEqual(client.get(path, HTTP_HOST='localhost', REMOTE_ADDR='192.0.2.2').data['count'], 0)
        response = client.get(path, HTTP_HOST='localhost')
        self.assertTrue(response.data['preview'])
        draft = response.data['results'][0]
        self.assertTrue(draft['preview_only'])
        self.assertIn('thumbnail?id=cover', draft['imagem_url_publica'])
        self.assertFalse(draft['download_disponivel'])

    @override_settings(DEBUG=True, RETRO_LOCAL_PREVIEW=True, RETRO_LOCAL_DOWNLOADS=True,
                       RETRO_DOWNLOADS_ENABLED=False, ALLOWED_HOSTS=['localhost', 'testserver'])
    def test_pending_drive_download_is_available_only_in_loopback_preview(self):
        self.audit([self.item('pending', 'Preview Demo.sfc', capabilities={})])
        version = VersaoRetro.objects.get()
        game = version.jogo
        client = APIClient()
        client.force_authenticate(user=User.objects.create_user('preview-player'))
        local = {'HTTP_HOST': 'localhost'}
        remote = {'HTTP_HOST': 'localhost', 'REMOTE_ADDR': '192.0.2.2'}
        detail = client.get(f'/api/retro/games/{game.slug_retro}/', **local)
        self.assertTrue(detail.data['download_disponivel'])
        acquire = f'/api/jogos/{game.pk}/gratuito/'
        self.assertEqual(client.post(acquire, **remote).status_code, 404)
        self.assertEqual(client.post(acquire, **local).status_code, 200)
        download = f'/api/jogos/{game.pk}/download/'
        payload = {'version': version.pk, 'part': 1}
        ticket = client.post(download, payload, format='json', **local)
        self.assertEqual(ticket.status_code, 200)
        path = ticket.data['path']
        self.assertEqual(client.get(path, **remote).status_code, 403)
        with override_settings(RETRO_LOCAL_DOWNLOADS=False):
            self.assertEqual(client.get(path, **local).status_code, 403)
        with patch('games.services.drive_download', return_value=FileResponse(
            BytesIO(b'preview'), as_attachment=True, filename='Preview Demo.sfc'
        )) as stream:
            response = client.get(path, **local)
            self.assertEqual(b''.join(response.streaming_content), b'preview')
            self.assertIn('/file/d/pending/view', stream.call_args.args[0].link_download)
        version.refresh_from_db()
        self.assertEqual(version.status, 'pending')

    def item(self, id, name, parts=('games', 'snes'), **kwargs):
        return {
            'id': id, 'name': name, 'mimeType': 'application/octet-stream', 'parts': parts,
            'size': '41', 'md5Checksum': id, 'capabilities': {'canDownload': True},
            'permissions': [{'type': 'anyone', 'role': 'reader'}], **kwargs,
        }

    def audit(self, items):
        report = ImportacaoRetro.objects.create(raiz=self.root)
        persist_inventory(report, items, [], True)
        return report.resumo

    def test_normalization_groups_versions_and_exact_cover_without_publishing(self):
        items = [
            self.item('us', 'A Game (USA) (Rev 1).sfc'),
            self.item('br', 'A Game (Brazil) (Portuguese).sfc'),
            self.item('cover', 'A Game.png', mimeType='image/png'),
            self.item('other', 'A Game 2.png', mimeType='image/png'),
            self.item('firmware', 'file.bin', ('onlinegames', 'bios')),
            self.item('duplicates', 'A Game (USA) (Rev 1).sfc', ('games', 'snes', 'duplicate'), md5Checksum='us'),
        ]
        stats = self.audit(items)
        self.assertEqual(stats['duplicados'], 1)
        self.assertEqual(stats['bios'], 1)
        self.assertEqual(stats['jogos'], 1)
        self.assertEqual(stats['versoes'], 2)
        game = Jogo.objects.get(retro_drive_key='super-nintendo:a-game')
        self.assertFalse(game.publicado_retro)
        self.assertFalse(game.gratuito)
        self.assertEqual(set(game.versoes_retro.values_list('regiao', flat=True)), {'Brasil', 'Estados Unidos'})
        self.assertEqual(ArteRetroDrive.objects.get(arquivo_id='cover').jogo, game)
        self.assertIsNone(ArteRetroDrive.objects.get(arquivo_id='other').jogo)
        self.assertFalse(ArteRetroDrive.objects.get(arquivo_id='cover').aprovado)
        self.audit(items)
        self.assertEqual(VersaoRetro.objects.count(), 2)
        self.assertEqual(ArquivoRetroDrive.objects.count(), 6)

    def test_missing_archive_parts_and_unverified_cue_are_ineligible(self):
        self.audit([
            self.item('one', 'Joined.7z.001'), self.item('three', 'Joined.7z.003'),
            self.item('cue', 'Disc.cue', ('games', 'ps1')),
            self.item('another', 'Other.7z.001'), self.item('more', 'Other.7z.002'),
        ])
        self.assertFalse(VersaoRetro.objects.get(jogo__titulo='Joined').disponivel)
        self.assertFalse(VersaoRetro.objects.get(jogo__titulo='Disc').disponivel)
        version = VersaoRetro.objects.get(jogo__titulo='Other')
        self.assertTrue(version.disponivel)
        self.assertFalse(version.integridade_confirmada)
        self.assertIn('última parte', version.integridade)
        self.assertEqual(parse_filename('Test.part02.rar').part, 2)

    @override_settings(RETRO_DOWNLOADS_ENABLED=True)
    def test_approval_required_and_revoked_when_drive_file_changes_or_disappears(self):
        entry = self.item('r1', 'Demo.sfc')
        self.audit([entry])
        version = VersaoRetro.objects.get()
        game = version.jogo
        game.licenca = 'CC0'
        game.publicado_retro = True
        game.save()
        user = User.objects.create_user('player')
        Biblioteca.objects.create(usuario=user, jogo=game)
        client = APIClient()
        client.force_authenticate(user=user)
        url = f'/api/jogos/{game.pk}/download/'
        data = {'version': version.pk, 'part': 1}
        self.assertEqual(client.post(url, data, format='json').status_code, 404)
        version.status = 'approved'
        version.licenca = 'CC0'
        version.fonte_licenca = 'https://example.test/licenca'
        version.full_clean()
        version.save()
        self.assertEqual(client.post(url, {'version': version.pk, 'part': 2}, format='json').status_code, 404)
        detail = client.get(f'/api/retro/games/{game.slug_retro}/').data
        self.assertTrue(detail['download_disponivel'])
        self.assertEqual(detail['versoes'][0]['arquivos'][0]['nome'], 'Demo.sfc')
        ticket = client.post(url, data, format='json')
        self.assertEqual(ticket.status_code, 200)
        with override_settings(RETRO_DOWNLOADS_ENABLED=False):
            self.assertFalse(client.get(f'/api/retro/games/{game.slug_retro}/').data['download_disponivel'])
            self.assertEqual(client.post(url, data, format='json').status_code, 403)
            self.assertEqual(client.get(ticket.data['path']).status_code, 403)
        with patch('games.services.drive_download', return_value=FileResponse(BytesIO(b'test'), as_attachment=True,
                                                                                 filename='Demo.sfc')) as download:
            response = client.get(ticket.data['path'])
            self.assertEqual(b''.join(response.streaming_content), b'test')
            self.assertIn('/file/d/r1/view', download.call_args.args[0].link_download)
        self.assertEqual(user.downloads.count(), 1)
        self.audit([{**entry, 'md5Checksum': 'different'}])
        self.assertEqual(client.post(url, data, format='json').status_code, 404)
        self.audit([])
        self.assertFalse(ArquivoRetroDrive.objects.get(pk='r1').presente)

    def test_public_markup_and_all_api_pages_are_read(self):
        folder = PublicFolder()
        folder.feed('<div class="flip-entries"><div class="flip-entry"><a href="https://drive.google.com/file/d/123/view">'
                    '<div class="flip-entry-title">A &amp; B.gba</div></a></div></div>')
        self.assertEqual(folder.entries, [{'id': '123', 'name': 'A & B.gba'}])
        with patch('games.retro_drive.read_url', side_effect=[
            b'{"files":[],"nextPageToken":"more"}', b'{"files":[{"id":"123"}]}',
        ]) as fetch:
            self.assertEqual(list(api_children('parent', api_key='test')), [{'id': '123'}])
        self.assertIn('pageToken=more', fetch.call_args.args[0])


@override_settings(RETRO_SHOWCASE_ENABLED=True, RETRO_DOWNLOADS_ENABLED=False)
class VerifiedRetroReleaseTest(TestCase):
    def test_only_reviewed_version_downloads_in_showcase(self):
        from importlib import import_module
        from django.apps import apps
        from types import SimpleNamespace

        release = import_module('games.migrations.0018_publica_tobu_revisado')
        release.publish_verified_tobu(apps, SimpleNamespace(connection=SimpleNamespace(alias='default')))
        game = Jogo.objects.get(retro_drive_key='game-boy-color:tobu_tobu_girl_deluxe')
        client = APIClient()
        detail = client.get(f'/api/retro/games/{game.slug_retro}/').data
        self.assertTrue(detail['download_disponivel'])
        self.assertIn('titlescreen_dx.png', detail['imagem_url_publica'])
        self.assertEqual(len(detail['versoes']), 1)
        unapproved = game.versoes_retro.get()
        unapproved.pk = None
        unapproved.chave = 'other-test-version'
        unapproved.download_liberado = False
        unapproved.save()

        user = User.objects.create_user('verified-retro-test')
        Biblioteca.objects.create(usuario=user, jogo=game)
        client.force_authenticate(user)
        url = f'/api/jogos/{game.pk}/download/'
        blocked = client.post(url, {'version': unapproved.pk, 'part': 1}, format='json')
        self.assertEqual(blocked.status_code, 403)
        self.assertEqual(client.get(f'/api/retro/games/{game.slug_retro}/').data['versoes'], detail['versoes'])
        ready = client.post(url, {
            'version': detail['versoes'][0]['id'], 'part': 1, 'inline_confirmation': True,
        }, format='json')
        response = client.get(ready.data['path'])
        self.assertEqual(response.status_code, 200)
        self.assertIn('tobu-tobu-girl-deluxe.zip', response['Content-Disposition'])
        with ZipFile(BytesIO(b''.join(response.streaming_content))) as package:
            self.assertEqual(sha256(package.read('tobudx.gb')).hexdigest(),
                             '0a0e8018dbbc8d7f8cd99f05e7cdc7b4cc9e358ecfe9377ebfb2291a84c6e310')
            self.assertIn('LICENSE-MIT.txt', package.namelist())
        response.close()

    def test_approved_retro_release_can_be_downloaded_without_an_account(self):
        from importlib import import_module
        from django.apps import apps
        from types import SimpleNamespace

        release = import_module('games.migrations.0018_publica_tobu_revisado')
        release.publish_verified_tobu(apps, SimpleNamespace(connection=SimpleNamespace(alias='default')))
        game = Jogo.objects.get(retro_drive_key='game-boy-color:tobu_tobu_girl_deluxe')
        version = game.versoes_retro.get(download_liberado=True)
        client = APIClient()
        endpoint = f'/api/retro/games/{game.slug_retro}/download/'

        version.download_liberado = False
        version.save(update_fields=['download_liberado'])
        blocked = client.post(endpoint, {'version': version.pk, 'part': 1}, format='json')
        self.assertEqual(blocked.status_code, 403)

        version.download_liberado = True
        version.save(update_fields=['download_liberado'])
        ticket = client.post(endpoint, {'version': version.pk, 'part': 1}, format='json')
        self.assertEqual(ticket.status_code, 200)
        downloaded = client.get(ticket.data['path'])
        self.assertEqual(downloaded.status_code, 200)
        self.assertIn('tobu-tobu-girl-deluxe.zip', downloaded['Content-Disposition'])
        with ZipFile(BytesIO(b''.join(downloaded.streaming_content))) as package:
            self.assertEqual(
                sha256(package.read('tobudx.gb')).hexdigest(),
                '0a0e8018dbbc8d7f8cd99f05e7cdc7b4cc9e358ecfe9377ebfb2291a84c6e310',
            )
        downloaded.close()
        self.assertEqual(DownloadRegistro.objects.count(), 0)

    def test_public_retro_download_requires_explicit_release_when_global_flag_is_off(self):
        from importlib import import_module
        from django.apps import apps
        from types import SimpleNamespace

        release = import_module('games.migrations.0018_publica_tobu_revisado')
        release.publish_verified_tobu(apps, SimpleNamespace(connection=SimpleNamespace(alias='default')))
        game = Jogo.objects.get(retro_drive_key='game-boy-color:tobu_tobu_girl_deluxe')
        version = game.versoes_retro.get(download_liberado=True)
        version.download_liberado = False
        version.save(update_fields=['download_liberado'])
        client = APIClient()
        response = client.post(
            f'/api/retro/games/{game.slug_retro}/download/',
            {'version': version.pk, 'part': 1},
            format='json',
        )
        self.assertEqual(response.status_code, 403)

    @override_settings(GOOGLE_DRIVE_API_KEY='')
    def test_verified_package_on_drive_uses_inline_confirmation(self):
        from importlib import import_module
        from types import SimpleNamespace
        from django.apps import apps

        editor = SimpleNamespace(connection=SimpleNamespace(alias='default'))
        import_module('games.migrations.0018_publica_tobu_revisado').publish_verified_tobu(apps, editor)
        url = 'https://drive.google.com/file/d/sample-reviewed-zip/view'
        version = VersaoRetro.objects.get(download_liberado=True)
        version.pacote_drive_url = url
        version.save(update_fields=['pacote_drive_url'])
        game = version.jogo
        user = User.objects.create_user('drive-package-test')
        Biblioteca.objects.create(usuario=user, jogo=game)
        client = APIClient()
        client.force_authenticate(user)
        endpoint = f'/api/jogos/{game.pk}/download/'
        selection = {'version': version.pk, 'part': 1, 'inline_confirmation': True}
        self.assertEqual(client.post(endpoint, selection, format='json').data,
                         {'requires_confirmation': True})
        ready = client.post(endpoint, {**selection, 'drive_confirmed': True}, format='json')
        with patch('games.services.drive_download') as download:
            download.return_value = FileResponse(BytesIO(b'zip'), as_attachment=True, filename='game.zip')
            response = client.get(ready.data['path'])
            self.assertEqual(response.status_code, 200)
            self.assertEqual(download.call_args.args[0].link_download, url)
            self.assertTrue(download.call_args.kwargs['confirmed'])
            response.close()
