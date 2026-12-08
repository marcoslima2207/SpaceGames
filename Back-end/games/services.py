from pathlib import Path
from urllib.parse import urlsplit

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import FileResponse, Http404, HttpResponseRedirect, JsonResponse
from django.shortcuts import get_object_or_404

from .models import Biblioteca, Carrinho, Favorito, Jogo
from .progression import award_xp


def download_game(user, game_id, redirect_external=False):
    game = get_object_or_404(Jogo, pk=game_id)
    if not Biblioteca.objects.filter(usuario=user, jogo=game).exists():
        raise PermissionDenied('Adicione este jogo à sua biblioteca para baixar.')

    if game.link_download:
        if urlsplit(game.link_download).scheme not in ('http', 'https'):
            raise Http404('O link de download está indisponível.')
        response = (
            HttpResponseRedirect(game.link_download) if redirect_external
            else JsonResponse({'url': game.link_download})
        )
    elif game.arquivo_instalacao:
        try:
            installation = game.arquivo_instalacao.open('rb')
        except (FileNotFoundError, OSError):
            raise Http404('O arquivo de instalação está indisponível.')
        response = FileResponse(
            installation, as_attachment=True,
            filename=Path(game.arquivo_instalacao.name).name,
        )
    else:
        raise Http404('Este jogo ainda não possui download disponível.')
    response['Cache-Control'] = 'private, no-store'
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
    items = list(Carrinho.objects.filter(usuario=user).select_related('jogo'))
    if not items:
        raise ValidationError('Seu carrinho está vazio.')
    for item in items:
        acquire_game(user, item.jogo)
    Carrinho.objects.filter(usuario=user, pk__in=[item.pk for item in items]).delete()
