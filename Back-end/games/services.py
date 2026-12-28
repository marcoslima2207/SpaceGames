from pathlib import Path
from types import SimpleNamespace
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth.models import User
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404

from .models import Biblioteca, Carrinho, DownloadRegistro, Favorito, Jogo, VersaoRetro
from .drive_download import drive_download, drive_file
from .progression import award_xp


def visible_account_games(retro_preview_downloads=False):
    games = Jogo.objects.publicos()
    if retro_preview_downloads:
        games |= Jogo.objects.filter(plataforma__isnull=False, retro_drive_key__isnull=False)
    return games


def preview_drive_files_available(files):
    # The preview import lacks Drive capabilities metadata. Drive still authorizes the transfer.
    return bool(files) and all(file.presente and file.visibilidade_publica for file in files)


def game_for_download(user, game_id, version_id=None, part=None, *, retro_preview_downloads=False):
    game = get_object_or_404(visible_account_games(retro_preview_downloads), pk=game_id)
    if (game.plataforma_id and not (settings.RETRO_DOWNLOADS_ENABLED or retro_preview_downloads)
            and not game.versoes_retro.filter(status='approved', disponivel=True, download_liberado=True).exists()):
        raise PermissionDenied('Os downloads Retro estão desativados até a revisão.')
    if not Biblioteca.objects.filter(usuario=user, jogo=game).exists():
        raise PermissionDenied('Adicione o jogo à sua biblioteca para baixar.')
    if game.retro_drive_key:
        version_file(game, version_id, part, retro_preview_downloads=retro_preview_downloads)
    elif version_id is not None or part is not None:
        raise Http404('Versão indisponível.')
    elif not (game.arquivo_instalacao or drive_file(game.link_download)):
        raise Http404('Este jogo ainda não possui arquivo disponível para download direto.')
    return game


def version_file(game, version_id, part, *, retro_preview_downloads=False):
    if type(version_id) is not int or version_id < 1 or type(part) is not int or part < 1:
        raise Http404('Selecione uma versão e um arquivo disponível.')
    if retro_preview_downloads:
        version = get_object_or_404(VersaoRetro.objects.exclude(status='rejected'), jogo=game, pk=version_id)
        files = list(version.arquivos.order_by('nome', 'drive_id'))
        if part > len(files) or not preview_drive_files_available(files):
            raise Http404('Esta versão não está disponível no Drive.')
        return files[part - 1]

    version = get_object_or_404(VersaoRetro, jogo=game, pk=version_id, status='approved', disponivel=True)
    if not (settings.RETRO_DOWNLOADS_ENABLED or version.download_liberado):
        raise PermissionDenied('Esta versão Retro ainda está em revisão.')
    if not version.licenca.strip() or not version.fonte_licenca or (
        version.integridade and not version.integridade_confirmada
    ):
        raise Http404('A licença ou a integridade desta versão precisa de revisão.')
    files = list(version.arquivos.order_by('nome', 'drive_id'))
    if part > len(files) or not all(f.presente and f.visibilidade_publica and f.pode_baixar for f in files):
        raise Http404('Esta versão não está disponível no Drive.')
    return files[part - 1]


def public_retro_download_target(slug, version_id, part):
    game = get_object_or_404(Jogo.objects.retro(), slug_retro=slug)
    if type(version_id) is not int or type(part) is not int:
        raise Http404('Selecione uma versão e um arquivo disponível.')
    version = get_object_or_404(VersaoRetro, jogo=game, pk=version_id, status='approved', disponivel=True)
    if not version.licenca.strip() or not version.fonte_licenca or (
        version.integridade and not version.integridade_confirmada
    ):
        raise Http404('A licença ou a integridade desta versão precisa de revisão.')
    file = version_file(game, version_id, part)
    return game, version, file


def _retro_file_response(game, version, file, *, confirmation_url=None, confirmed=False):
    if version.pacote_drive_url:
        origin = SimpleNamespace(titulo=game.titulo, link_download=version.pacote_drive_url)
        response = drive_download(origin, confirmation_url=confirmation_url, confirmed=confirmed)
    elif version.pacote_verificado:
        name = Path(version.pacote_verificado).name
        path = Path(__file__).with_name('verified_retro') / name
        try:
            installation = path.open('rb')
        except FileNotFoundError as error:
            raise Http404('O pacote verificado está indisponível.') from error
        response = FileResponse(installation, as_attachment=True, filename=name)
    else:
        query = '?' + urlencode({'resourcekey': file.resource_key}) if file.resource_key else ''
        origin = SimpleNamespace(
            titulo=game.titulo,
            link_download=f'https://drive.google.com/file/d/{file.drive_id}/view{query}',
        )
        response = drive_download(origin, confirmation_url=confirmation_url, confirmed=confirmed)
    response['Cache-Control'] = 'private, no-store'
    response['Referrer-Policy'] = 'no-referrer'
    response['X-Content-Type-Options'] = 'nosniff'
    return response


def public_retro_download(slug, version_id, part, *, confirmation_url=None, confirmed=False):
    game, version, file = public_retro_download_target(slug, version_id, part)
    return _retro_file_response(
        game, version, file, confirmation_url=confirmation_url, confirmed=confirmed,
    )


def download_game(user, game_id, *, confirmation_url=None, confirmed=False, version_id=None, part=None,
                  retro_preview_downloads=False):
    game = game_for_download(user, game_id, version_id, part, retro_preview_downloads=retro_preview_downloads)
    if game.retro_drive_key:
        file = version_file(game, version_id, part, retro_preview_downloads=retro_preview_downloads)
        version = file.versoes.get(jogo=game, pk=version_id)
        response = _retro_file_response(
            game, version, file, confirmation_url=confirmation_url, confirmed=confirmed,
        )
    elif game.arquivo_instalacao:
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
