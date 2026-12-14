from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404

from .models import Biblioteca, Carrinho, DownloadRegistro, Favorito, Jogo
from .drive_download import drive_download, drive_file
from .progression import award_xp


def game_for_download(user, game_id):
    game = get_object_or_404(Jogo.objects.publicos(), pk=game_id)
    if not Biblioteca.objects.filter(usuario=user, jogo=game).exists():
        raise PermissionDenied('Adicione o jogo à sua biblioteca para baixar.')
    if not (game.arquivo_instalacao or drive_file(game.link_download)):
        raise Http404('Este jogo ainda não possui arquivo disponível para download direto.')
    return game


def download_game(user, game_id, *, confirmation_url=None, confirmed=False):
    game = game_for_download(user, game_id)
    if game.arquivo_instalacao:
        try:
            installation = game.arquivo_instalacao.open('rb')
        except FileNotFoundError as error:
            if not drive_file(game.link_download):
                raise Http404('O arquivo de instalação está indisponível.') from error
            response = drive_download(game, confirmation_url=confirmation_url, confirmed=confirmed)
        else:
            response = FileResponse(
                installation, as_attachment=True, filename=Path(game.arquivo_instalacao.name).name,
            )
    else:
        response = drive_download(game, confirmation_url=confirmation_url, confirmed=confirmed)

    response['Cache-Control'] = 'private, no-store'
    response['Referrer-Policy'] = 'no-referrer'
    response['X-Content-Type-Options'] = 'nosniff'
    if response.get('Content-Disposition', '').startswith('attachment'):
        DownloadRegistro.objects.create(
            usuario=user, jogo=game, titulo=game.titulo, plataforma_id=game.plataforma_id,
            area='retro' if game.plataforma_id else 'pc',
        )
    return response


@transaction.atomic
def acquire_game(user, game):
    _, created = Biblioteca.objects.get_or_create(usuario=user, jogo=game, defaults={'preco_pago': 0})
    award_xp(user, 'library', game.pk)
    return created


@transaction.atomic
def toggle_favorite(user, game):
    User.objects.select_for_update().get(pk=user.pk)
    favorite, created = Favorito.objects.get_or_create(usuario=user, jogo=game)
    if created:
        award_xp(user, 'favorite', game.pk)
    else:
        favorite.delete()
    return created


@transaction.atomic
def checkout_demo(user):
    if not settings.DEMO_CHECKOUT_ENABLED:
        raise PermissionDenied('A simulação de compra está desativada.')

    User.objects.select_for_update().get(pk=user.pk)
    items = list(Carrinho.objects.filter(usuario=user, jogo__in=Jogo.objects.publicos()).select_related('jogo'))
    if not items:
        raise ValidationError('Seu carrinho está vazio.')
    for item in items:
        acquire_game(user, item.jogo)
    Carrinho.objects.filter(usuario=user, pk__in=[item.pk for item in items]).delete()
