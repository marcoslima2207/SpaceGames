from base64 import b64encode
from urllib.parse import urlencode

from django.contrib.auth.models import User
from django.contrib.auth.forms import PasswordChangeForm
from django.shortcuts import get_object_or_404
from django.core import signing
from django.http import HttpResponseForbidden
from django.urls import reverse
from django.views.decorators.http import require_GET
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.conf import settings
from django.db.models import Avg, Count, Exists, OuterRef, Prefetch, Q
from django.utils.dateparse import parse_date
from django.http import Http404
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser, SAFE_METHODS
from rest_framework.pagination import PageNumberPagination
from .retro_showcase import catalog_snapshot, filter_snapshot, snapshot_categories, snapshot_platform_counts
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError

from .account_security import issue_token, mark_password_change
from .models import (
    AccountAvatar, ArteRetroDrive, Avaliacao, Biblioteca, Carrinho, Categoria, Cliente, DownloadRegistro,
    Emulador, Jogo, Plataforma, Venda,
)
from .serializers import (
    JogoSerializer,
    ClienteSerializer,
    VendaSerializer,
    AvaliacaoSerializer,
    RegistrationSerializer,
    AccountUpdateSerializer,
)
from .progression import PILOTS, PILOT_CATALOG, award_xp, mission_reference, player_progress
from .drive_download import drive_file
from .services import (
    acquire_game, checkout_demo, download_game, game_for_download, public_retro_download,
    public_retro_download_target, toggle_favorite, visible_account_games,
)

from .permissions import (
    IsAdmin,
    IsFuncionarioOuAdmin
)


class JogoViewSet(viewsets.ModelViewSet):
    serializer_class = JogoSerializer

    def get_queryset(self):
        return Jogo.objects.pc().select_related('categoria').annotate(
            nota_media_comunidade=Avg('avaliacoes__nota'),
            avaliacoes_total=Count('avaliacoes', distinct=True),
        )

    def get_permissions(self):
        if self.request.method in SAFE_METHODS:
            return [AllowAny()]
        return [(IsAdminUser | IsFuncionarioOuAdmin)()]


class ClienteViewSet(viewsets.ModelViewSet):
    queryset = Cliente.objects.all()
    serializer_class = ClienteSerializer
    permission_classes = [IsFuncionarioOuAdmin]


class VendaViewSet(viewsets.ModelViewSet):
    queryset = Venda.objects.all()
    serializer_class = VendaSerializer
    permission_classes = [IsAdmin]


@api_view(['POST'])
@permission_classes([AllowAny])
def register_api(request):
    serializer = RegistrationSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    try:
        with transaction.atomic():
            user = serializer.save()
    except IntegrityError:
        return Response({'detail': 'Este usuário já existe.'}, status=status.HTTP_400_BAD_REQUEST)
    refresh = issue_token(user)
    return Response({'access': str(refresh.access_token), 'refresh': str(refresh)}, status=status.HTTP_201_CREATED)


@api_view(['GET', 'PATCH'])
@permission_classes([IsAuthenticated])
def account_summary(request):
    if request.method == 'PATCH':
        serializer = AccountUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        changes = serializer.validated_data
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            if 'pilot_id' in changes:
                pilot = PILOTS.get(changes['pilot_id'])
                if pilot is None:
                    return Response({'detail': 'Avatar desconhecido.'}, status=status.HTTP_400_BAD_REQUEST)
                if player_progress(user)['level'] < pilot['level']:
                    return Response({'detail': 'Este avatar ainda está bloqueado.'}, status=status.HTTP_400_BAD_REQUEST)
                avatar, _ = AccountAvatar.objects.get_or_create(user=user, defaults={'image': b''})
                avatar.pilot = pilot['id']
                avatar.save(update_fields=['pilot'])
            if 'first_name' in changes:
                user.first_name = changes['first_name']
                user.save(update_fields=['first_name'])
                request.user.first_name = user.first_name
            if 'avatar' in changes:
                AccountAvatar.objects.update_or_create(
                    user=user, defaults={'image': changes['avatar'], 'pilot': ''},
                )
            elif changes['remove_avatar']:
                avatar = AccountAvatar.objects.filter(user=user).first()
                if avatar and avatar.pilot and avatar.image:
                    avatar.pilot = ''
                    avatar.save(update_fields=['pilot'])
                elif avatar:
                    avatar.image = b''
                    avatar.pilot = ''
                    avatar.save(update_fields=['image', 'pilot'])
            profile_fields = {key: changes[key] for key in ('bio', 'banner') if key in changes}
            if changes['remove_banner']:
                profile_fields['banner'] = b''
            if profile_fields:
                AccountAvatar.objects.update_or_create(user=user, defaults=profile_fields)

    account = _account_data(request)
    avatar = AccountAvatar.objects.filter(user=request.user).first()
    account['user']['pilot'] = PILOTS.get(avatar.pilot) if avatar else None
    account['user']['bio'] = avatar.bio if avatar else ''
    account['user']['banner_url'] = _image_url(avatar.banner) if avatar else None
    account['user']['avatar_url'] = (
        _image_url(avatar.image)
        if avatar and avatar.image and not account['user']['pilot'] else None
    )
    account['pilots'] = PILOT_CATALOG
    account['total_downloads'] = request.user.downloads.count()
    account['activities'] = _activities(request.user)
    response = Response(account)
    response['Cache-Control'] = 'private, no-store'
    return response


def _image_url(content):
    return 'data:image/webp;base64,' + b64encode(content).decode('ascii') if content else None


@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def logout_api(request):
    token = request.data.get('refresh')
    if isinstance(token, str):
        try:
            RefreshToken(token).blacklist()
        except TokenError:
            pass
    return Response(status=status.HTTP_204_NO_CONTENT)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password_api(request):
    with transaction.atomic():
        user = User.objects.select_for_update().get(pk=request.user.pk)
        form = PasswordChangeForm(user, request.data)
        if not form.is_valid():
            return Response(form.errors, status=status.HTTP_400_BAD_REQUEST)
        form.save()
        mark_password_change(user)
    return Response(status=status.HTTP_204_NO_CONTENT)


def _activities(user):
    activity = []
    for kind, records, field in (
        ('library', user.biblioteca.select_related('jogo').all(), 'data_compra'),
        ('favorite', user.favoritos.select_related('jogo').all(), 'data_adicionado'),
        ('review', user.avaliacoes.select_related('jogo').all(), 'data_criacao'),
        ('download', user.downloads.all(), 'data'),
    ):
        activity.extend({
            'type': kind,
            'title': item.titulo if kind == 'download' else item.jogo.titulo,
            'date': getattr(item, field),
        } for item in records[:20])
    return sorted(activity, key=lambda item: item['date'], reverse=True)[:20]


def _game_filter(queryset, request):
    area = request.query_params.get('area')
    if area == 'pc':
        queryset = queryset.pc()
    elif area == 'retro':
        queryset = queryset.retro()
    platform = request.query_params.get('platform')
    if platform:
        queryset = queryset.filter(plataforma__slug=platform)
    return queryset


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def favorites_api(request):
    games = Jogo.objects.publicos().filter(favoritos__usuario=request.user).select_related('categoria', 'plataforma')
    return Response(JogoSerializer(_game_filter(games, request), many=True, context={'request': request}).data,
                    headers={'Cache-Control': 'private, no-store'})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def downloads_api(request):
    records = request.user.downloads.select_related('jogo', 'plataforma')
    for field, parameter in (('area', 'area'), ('plataforma__slug', 'platform')):
        if value := request.query_params.get(parameter):
            records = records.filter(**{field: value})
    if value := request.query_params.get('date'):
        try:
            day = parse_date(value)
        except ValueError:
            day = None
        if day is None:
            return Response({'detail': 'Informe a data no formato AAAA-MM-DD.'}, status=400)
        records = records.filter(data__date=day)
    pager = PageNumberPagination()
    pager.page_size = 30
    page = pager.paginate_queryset(records, request)
    response = pager.get_paginated_response([{
        'id': record.id, 'game_id': record.jogo_id, 'title': record.titulo, 'area': record.area,
        'platform': record.plataforma.nome if record.plataforma else None, 'date': record.data,
    } for record in page])
    response['Cache-Control'] = 'private, no-store'
    return response


@api_view(['GET'])
@permission_classes([AllowAny])
def retro_catalog_api(request, slug=None):
    preview = _local_retro_preview(request)
    if _public_retro_showcase(request):
        released = Jogo.objects.retro().filter(
            versoes_retro__status='approved', versoes_retro__disponivel=True,
            versoes_retro__download_liberado=True,
        ).select_related('categoria', 'plataforma').distinct()
        if slug:
            game = released.filter(slug_retro=slug).first()
            if game:
                return Response(JogoSerializer(game, context={'request': request, 'retro_detail': True}).data)
            entry = catalog_snapshot().get(slug)
            if entry is None:
                raise Http404
            return Response(entry)
        entries = filter_snapshot(request.query_params)
        pager = PageNumberPagination()
        pager.page_size = 24
        paginated = 'page' in request.query_params
        page = pager.paginate_queryset(entries, request) if paginated else entries[:24]
        approved = {
            game.slug_retro: JogoSerializer(game, context={'request': request}).data
            for game in released.filter(slug_retro__in=[entry['slug_retro'] for entry in page])
        }
        results = [approved.get(entry['slug_retro'], entry) for entry in page]
        if not paginated:
            return Response(results)
        response = pager.get_paginated_response(results)
        response.data['showcase'] = True
        return response
    games = _retro_games(request).select_related('categoria', 'plataforma')
    context = {'request': request, 'retro_preview': preview,
               'retro_preview_downloads': _local_retro_downloads(request)}
    if preview:
        covers = ArteRetroDrive.objects.filter(
            tipo='cover', arquivo__presente=True, arquivo__visibilidade_publica=True,
        ).select_related('arquivo').order_by('-aprovado', 'pk')
        games = games.annotate(preview_has_cover=Exists(covers.filter(jogo_id=OuterRef('pk')))).prefetch_related(
            Prefetch('artes_drive', queryset=covers, to_attr='preview_covers'),
        ).order_by('-preview_has_cover', '-data_criacao', '-pk')
    if slug:
        return Response(JogoSerializer(get_object_or_404(games, slug_retro=slug),
                                      context={**context, 'retro_detail': True}).data)
    games = _game_filter(games, request)
    if term := request.query_params.get('q', '').strip():
        games = games.filter(Q(titulo__icontains=term) | Q(descricao__icontains=term))
    if category := request.query_params.get('category'):
        games = games.filter(categoria__slug=category)
    if region := request.query_params.get('region', '').strip()[:80]:
        versions = Q(versoes_retro__regiao__icontains=region)
        if not preview:
            versions &= Q(versoes_retro__status='approved')
        games = games.filter(Q(regiao__icontains=region) | versions).distinct()
    if request.query_params.get('sort') == 'popular':
        games = games.annotate(download_count=Count('downloadregistro')).order_by('-download_count', '-data_criacao')
    if 'page' not in request.query_params:
        return Response(JogoSerializer(games[:24], many=True, context=context).data)
    pager = PageNumberPagination()
    pager.page_size = 24
    response = pager.get_paginated_response(JogoSerializer(pager.paginate_queryset(games, request), many=True, context=context).data)
    if preview:
        response.data['preview'] = True
        response.data['preview_downloads'] = context['retro_preview_downloads']
        response['Cache-Control'] = 'private, no-store'
    return response


def _local_retro_preview(request):
    return (
        settings.DEBUG and getattr(settings, 'RETRO_LOCAL_PREVIEW', False)
        and request.get_host().split(':', 1)[0] in {'localhost', '127.0.0.1'}
        and request.META.get('REMOTE_ADDR') in {'127.0.0.1', '::1'}
    )


def _local_retro_downloads(request):
    return (
        _local_retro_preview(request) and settings.RETRO_LOCAL_DOWNLOADS
        and settings.DATABASES['default']['ENGINE'] == 'django.db.backends.sqlite3'
    )


def _retro_games(request):
    if _local_retro_preview(request):
        return Jogo.objects.filter(plataforma__isnull=False, retro_drive_key__isnull=False)
    return Jogo.objects.retro()


def _public_retro_showcase(request):
    return settings.RETRO_SHOWCASE_ENABLED and not _local_retro_preview(request)


@api_view(['GET'])
@permission_classes([AllowAny])
def platforms_api(request):
    if _public_retro_showcase(request):
        counts = snapshot_platform_counts()
        return Response([
            {**platform, 'total': counts[platform['slug']]}
            for platform in Plataforma.objects.values('nome', 'slug', 'descricao', 'imagem_url')
        ])
    platforms = Plataforma.objects.annotate(total=Count('jogos', filter=Q(jogos__in=_retro_games(request))))
    return Response(list(platforms.values('nome', 'slug', 'descricao', 'imagem_url', 'total')))


@api_view(['GET'])
@permission_classes([AllowAny])
def retro_categories_api(request):
    if _public_retro_showcase(request):
        return Response(snapshot_categories())
    categories = Categoria.objects.filter(jogos__in=_retro_games(request)).distinct()
    return Response(list(categories.values('nome', 'slug')))


@api_view(['GET'])
@permission_classes([AllowAny])
def emulators_api(request):
    emulators = Emulador.objects.prefetch_related('plataformas')
    if platform := request.query_params.get('platform'):
        emulators = emulators.filter(plataformas__slug=platform)
    return Response([{
        'nome': emulator.nome, 'site': emulator.site, 'guia': emulator.guia, 'sistemas': emulator.sistemas,
        'plataformas': [platform.nome for platform in emulator.plataformas.all()],
    } for emulator in emulators])


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def claim_mission_api(request):
    award_xp(request.user, 'mission', mission_reference())
    return Response(player_progress(request.user))


def _account_data(request):
    games = visible_account_games(_local_retro_downloads(request)).select_related('categoria', 'plataforma')
    favorite_games = games.filter(favoritos__usuario=request.user)
    library_games = games.filter(biblioteca__usuario=request.user)
    cart_items = Carrinho.objects.filter(usuario=request.user, jogo__in=games).select_related('jogo', 'jogo__plataforma')
    return {
        'user': {
            'username': request.user.username,
            'email': request.user.email,
            'first_name': request.user.first_name,
            'date_joined': request.user.date_joined,
        },
        'progress': player_progress(request.user),
        'favoritos': JogoSerializer(favorite_games, many=True, context={'request': request}).data,
        'biblioteca': JogoSerializer(library_games, many=True, context={'request': request}).data,
        'carrinho': [{
            'id': item.id,
            'jogo': JogoSerializer(item.jogo, context={'request': request}).data,
            'quantidade': item.quantidade,
            'subtotal': item.get_subtotal(),
        } for item in cart_items],
    }


def _auth_game_response(request, message):
    return Response({'detail': message, 'account': _account_data(request)})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def toggle_favorite_api(request, jogo_id):
    jogo = get_object_or_404(visible_account_games(_local_retro_downloads(request)), id=jogo_id)
    created = toggle_favorite(request.user, jogo)
    return _auth_game_response(request, 'Jogo favoritado.' if created else 'Jogo removido dos favoritos.')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_cart_api(request, jogo_id):
    jogo = get_object_or_404(Jogo.objects.publicos(), id=jogo_id)
    if Biblioteca.objects.filter(usuario=request.user, jogo=jogo).exists():
        return Response({'detail': 'Você já possui este jogo na biblioteca.'}, status=status.HTTP_400_BAD_REQUEST)
    Carrinho.objects.get_or_create(usuario=request.user, jogo=jogo, defaults={'quantidade': 1})
    return _auth_game_response(request, 'Jogo adicionado ao carrinho.')


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def remove_cart_api(request, item_id):
    item = get_object_or_404(Carrinho, id=item_id, usuario=request.user)
    item.delete()
    return _auth_game_response(request, 'Item removido do carrinho.')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_free_game_api(request, jogo_id):
    preview_downloads = _local_retro_downloads(request)
    games = visible_account_games(preview_downloads).filter(id=jogo_id)
    if not preview_downloads:
        games = games.filter(gratuito=True)
    jogo = get_object_or_404(games)
    acquire_game(request.user, jogo)
    return _auth_game_response(request, 'Jogo gratuito adicionado à biblioteca.')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def checkout_api(request):
    if request.data.get('confirm_simulation') is not True:
        return Response(
            {'detail': 'Confirme a simulação de compra para continuar.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    try:
        checkout_demo(request.user)
    except ValidationError as error:
        return Response({'detail': error.messages[0]}, status=status.HTTP_400_BAD_REQUEST)
    return _auth_game_response(request, 'Simulação concluída. Jogos adicionados à biblioteca.')


_DOWNLOAD_TICKET_SALT = 'spacegames.game-download'
_PUBLIC_RETRO_DOWNLOAD_TICKET_SALT = 'spacegames.public-retro-download'


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def download_game_api(request, jogo_id):
    if request.method == 'GET':
        return download_game(request.user, jogo_id)
    version, part = request.data.get('version'), request.data.get('part')
    local_downloads = _local_retro_downloads(request)
    game = game_for_download(request.user, jogo_id, version, part, retro_preview_downloads=local_downloads)
    inline_confirmation = request.data.get('inline_confirmation') is True
    drive_confirmed = inline_confirmation and request.data.get('drive_confirmed') is True
    packaged = game.retro_drive_key and game.versoes_retro.filter(
        pk=version, pacote_drive_url='',
    ).exclude(pacote_verificado='').exists()
    if (inline_confirmation and not drive_confirmed and not settings.GOOGLE_DRIVE_API_KEY
            and not packaged and (game.retro_drive_key or drive_file(game.link_download))):
        return Response({'requires_confirmation': True}, headers={'Cache-Control': 'private, no-store'})

    ticket = signing.dumps({'user': request.user.pk, 'game': jogo_id, 'version': version, 'part': part,
                            'drive_confirmed': drive_confirmed, 'local_preview': local_downloads},
                           salt=_DOWNLOAD_TICKET_SALT)
    path = reverse('download_game_file', kwargs={'jogo_id': jogo_id})
    response = Response({'path': f'{path}?ticket={ticket}'})
    response['Cache-Control'] = 'private, no-store'
    return response


@require_GET
def download_game_file(request, jogo_id):
    signed_ticket = request.GET.get('ticket', '')
    try:
        ticket = signing.loads(signed_ticket, salt=_DOWNLOAD_TICKET_SALT, max_age=120)
    except signing.BadSignature:
        return expired_download_response()
    if ticket['game'] != jogo_id or (ticket.get('local_preview') and not _local_retro_downloads(request)):
        return expired_download_response()
    user = get_object_or_404(User, pk=ticket['user'], is_active=True)
    confirmation_query = urlencode({'ticket': signed_ticket, 'confirm_drive': '1'})
    return download_game(
        user, jogo_id,
        confirmation_url=f'?{confirmation_query}',
        confirmed=ticket.get('drive_confirmed') is True or request.GET.get('confirm_drive') == '1',
        version_id=ticket.get('version'), part=ticket.get('part'),
        retro_preview_downloads=ticket.get('local_preview') is True,
    )


@api_view(['POST'])
@permission_classes([AllowAny])
def public_retro_download_api(request, slug):
    version_id, part = request.data.get('version'), request.data.get('part')
    game, version, _ = public_retro_download_target(slug, version_id, part)
    inline_confirmation = request.data.get('inline_confirmation') is True
    drive_confirmed = inline_confirmation and request.data.get('drive_confirmed') is True
    packaged = bool(version.pacote_verificado) and not version.pacote_drive_url
    if inline_confirmation and not drive_confirmed and not settings.GOOGLE_DRIVE_API_KEY and not packaged:
        return Response({'requires_confirmation': True}, headers={'Cache-Control': 'private, no-store'})

    ticket = signing.dumps(
        {'slug': game.slug_retro, 'version': version_id, 'part': part, 'drive_confirmed': drive_confirmed},
        salt=_PUBLIC_RETRO_DOWNLOAD_TICKET_SALT,
    )
    path = reverse('public_retro_download_file', kwargs={'slug': game.slug_retro})
    response = Response({'path': f'{path}?ticket={ticket}'})
    response['Cache-Control'] = 'private, no-store'
    return response


@require_GET
def public_retro_download_file(request, slug):
    signed_ticket = request.GET.get('ticket', '')
    try:
        ticket = signing.loads(signed_ticket, salt=_PUBLIC_RETRO_DOWNLOAD_TICKET_SALT, max_age=120)
    except signing.BadSignature:
        return expired_download_response()
    if ticket.get('slug') != slug:
        return expired_download_response()
    confirmation_url = '?' + urlencode({'ticket': signed_ticket, 'confirm_drive': '1'})
    return public_retro_download(
        slug, ticket.get('version'), ticket.get('part'),
        confirmation_url=confirmation_url,
        confirmed=ticket.get('drive_confirmed') is True or request.GET.get('confirm_drive') == '1',
    )


def expired_download_response():
    return HttpResponseForbidden('Link de download inválido ou expirado. Gere outro no SpaceGames.', content_type='text/plain; charset=utf-8', headers={'Cache-Control': 'private, no-store'})


@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def reviews_api(request, jogo_id):
    jogo = get_object_or_404(Jogo.objects.publicos(), id=jogo_id)
    if request.method == 'GET':
        reviews = Avaliacao.objects.filter(jogo=jogo).select_related('usuario')
        return Response(AvaliacaoSerializer(reviews, many=True).data)
    if not request.user.is_authenticated:
        return Response({'detail': 'Faça login para avaliar este jogo.'}, status=status.HTTP_401_UNAUTHORIZED)
    nota = request.data.get('nota')
    if not isinstance(nota, int) or nota < 1 or nota > 5:
        return Response({'detail': 'A nota deve estar entre 1 e 5.'}, status=status.HTTP_400_BAD_REQUEST)
    with transaction.atomic():
        review, _ = Avaliacao.objects.update_or_create(
            usuario=request.user, jogo=jogo,
            defaults={'nota': nota, 'comentario': request.data.get('comentario', '')}
        )
        award_xp(request.user, 'review', jogo.pk)
    return Response(AvaliacaoSerializer(review).data, status=status.HTTP_201_CREATED)
