from django.apps import apps
from django.db import connection
from django.test import TestCase

from .models import Jogo
from .pc_catalog_batch import add_december_pc_games


class DecemberPcCatalogTest(TestCase):
    def test_batch_preserves_existing_games_and_marks_unavailable_files(self):
        original = Jogo.objects.create(titulo='Jogo existente', descricao='Descrição preservada')
        add_december_pc_games(apps, connection)
        add_december_pc_games(apps, connection)

        original.refresh_from_db()
        self.assertEqual(original.descricao, 'Descrição preservada')
        self.assertEqual(Jogo.objects.pc().count(), 26)
        response = self.client.get('/api/pc/games/')
        games = {game['titulo']: game for game in response.json()}
        self.assertEqual(sum(game['download_disponivel'] for game in games.values()), 23)
        self.assertFalse(games['The Simpsons: Hit & Run']['download_disponivel'])
        self.assertFalse(games['Need for Speed: Underground 2']['download_disponivel'])
        self.assertNotIn('link_download', games['Duke Nukem 3D'])
