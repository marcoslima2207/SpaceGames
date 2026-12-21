from django.apps import apps
from django.db import connection
from django.test import TestCase

from .models import Jogo
from .pc_catalog_batch import add_december_pc_games, add_december_21_games


class DecemberPcCatalogTest(TestCase):
    def test_new_batch_preserves_edits_and_only_offers_individual_public_files(self):
        add_december_21_games(apps, connection)
        Jogo.objects.filter(titulo='Cuphead').update(descricao='Texto revisado')
        add_december_21_games(apps, connection)
        response = self.client.get('/api/pc/games/')
        games = response.json()
        self.assertEqual(len(games), 16)
        dragon_ball = next(game for game in games if game['titulo'] == 'Dragon Ball Z: Budokai Tenkaichi 3')
        self.assertTrue(dragon_ball['download_disponivel'])
        self.assertEqual(Jogo.objects.get(titulo='Cuphead').descricao, 'Texto revisado')
        self.assertEqual(
            {game['titulo'] for game in games if not game['download_disponivel']},
            {'Fallout 2', "Five Nights at Freddy's", 'Rayman Origins'},
        )
        self.assertTrue(all('link_download' not in game for game in games))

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
