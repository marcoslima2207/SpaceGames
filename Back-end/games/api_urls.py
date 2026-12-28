from rest_framework.routers import DefaultRouter
from django.urls import path
from .api_views import (
	JogoViewSet, ClienteViewSet, VendaViewSet, register_api, account_summary, claim_mission_api,
	toggle_favorite_api, add_cart_api, remove_cart_api, add_free_game_api,
	checkout_api,
	reviews_api,
    download_game_api, download_game_file,
    change_password_api, logout_api, favorites_api, downloads_api, retro_catalog_api, platforms_api, emulators_api,
    retro_categories_api, public_retro_download_api, public_retro_download_file,
)

router = DefaultRouter()

router.register(r'jogos', JogoViewSet, basename='jogos')
router.register(r'clientes', ClienteViewSet, basename='clientes')
router.register(r'vendas', VendaViewSet, basename='vendas')

urlpatterns = router.urls
urlpatterns += [
	path('auth/register/', register_api, name='api_register'),
	path('auth/me/', account_summary, name='account_summary'),
    path('auth/password/', change_password_api, name='change_password_api'),
    path('auth/logout/', logout_api, name='logout_api'),
    path('pc/games/', JogoViewSet.as_view({'get': 'list'}), name='pc_catalog_api'),
    path('retro/games/', retro_catalog_api, name='retro_catalog_api'),
    path('retro/games/<slug:slug>/', retro_catalog_api, name='retro_detail_api'),
    path('retro/games/<slug:slug>/download/', public_retro_download_api, name='public_retro_download_api'),
    path('retro/games/<slug:slug>/download/arquivo/', public_retro_download_file, name='public_retro_download_file'),
    path('retro/platforms/', platforms_api, name='retro_platforms_api'),
    path('retro/categories/', retro_categories_api, name='retro_categories_api'),
    path('retro/emulators/', emulators_api, name='retro_emulators_api'),
    path('favorites/', favorites_api, name='favorites_api'),
    path('downloads/', downloads_api, name='downloads_api'),
    path('auth/mission/', claim_mission_api, name='claim_mission_api'),
	path('jogos/<int:jogo_id>/favorito/', toggle_favorite_api, name='toggle_favorite_api'),
	path('jogos/<int:jogo_id>/carrinho/', add_cart_api, name='add_cart_api'),
	path('carrinho/<int:item_id>/', remove_cart_api, name='remove_cart_api'),
	path('jogos/<int:jogo_id>/gratuito/', add_free_game_api, name='add_free_game_api'),
	path('carrinho/finalizar/', checkout_api, name='checkout_api'),
	path('jogos/<int:jogo_id>/avaliacoes/', reviews_api, name='reviews_api'),
    path('jogos/<int:jogo_id>/download/', download_game_api, name='download_game_api'),
    path('jogos/<int:jogo_id>/download/arquivo/', download_game_file, name='download_game_file'),
]
