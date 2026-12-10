from base64 import b64encode
from urllib.parse import urlencode

from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404
from django.core import signing
from django.http import HttpResponseForbidden
from django.urls import reverse
from django.views.decorators.http import require_GET
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from rest_framework import status, viewsets
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated, IsAdminUser, SAFE_METHODS
from rest_framework_simplejwt.tokens import RefreshToken

from .models import Jogo, Cliente, Venda, Carrinho, Biblioteca, Avaliacao, AccountAvatar
from .serializers import (
    JogoSerializer,
    ClienteSerializer,
    VendaSerializer,
    AvaliacaoSerializer,
    RegistrationSerializer,
    AccountUpdateSerializer,
)
from .progression import PILOTS, PILOT_CATALOG, award_xp, mission_reference, player_progress
from .services import acquire_game, checkout_demo, download_game, game_for_download, toggle_favorite

from .permissions import (
    IsAdmin,
    IsFuncionarioOuAdmin
)


class JogoViewSet(viewsets.ModelViewSet):
    queryset = Jogo.objects.all()
    serializer_class = JogoSerializer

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
    refresh = RefreshToken.for_user(user)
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
                    avatar.delete()

    account = _account_data(request)
    avatar = AccountAvatar.objects.filter(user=request.user).first()
    account['user']['pilot'] = PILOTS.get(avatar.pilot) if avatar else None
    account['user']['avatar_url'] = (
        'data:image/webp;base64,' + b64encode(avatar.image).decode('ascii')
        if avatar and avatar.image and not account['user']['pilot'] else None
    )
    account['pilots'] = PILOT_CATALOG
    response = Response(account)
    response['Cache-Control'] = 'private, no-store'
    return response


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def claim_mission_api(request):
    award_xp(request.user, 'mission', mission_reference())
    return Response(player_progress(request.user))


def _account_data(request):
    favorite_games = Jogo.objects.filter(favoritos__usuario=request.user).distinct()
    library_games = Jogo.objects.filter(biblioteca__usuario=request.user).distinct()
    cart_items = Carrinho.objects.filter(usuario=request.user).select_related('jogo')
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
    jogo = get_object_or_404(Jogo, id=jogo_id)
    created = toggle_favorite(request.user, jogo)
    return _auth_game_response(request, 'Jogo favoritado.' if created else 'Jogo removido dos favoritos.')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_cart_api(request, jogo_id):
    jogo = get_object_or_404(Jogo, id=jogo_id)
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
    jogo = get_object_or_404(Jogo, id=jogo_id, gratuito=True)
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


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def download_game_api(request, jogo_id):
    if request.method == 'GET':
        return download_game(request.user, jogo_id)
    game_for_download(request.user, jogo_id)
    ticket = signing.dumps({'user': request.user.pk, 'game': jogo_id}, salt=_DOWNLOAD_TICKET_SALT)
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
    if ticket['game'] != jogo_id:
        return expired_download_response()
    user = get_object_or_404(User, pk=ticket['user'], is_active=True)
    confirmation_query = urlencode({'ticket': signed_ticket, 'confirm_drive': '1'})
    return download_game(
        user, jogo_id,
        confirmation_url=f'?{confirmation_query}',
        confirmed=request.GET.get('confirm_drive') == '1',
    )


def expired_download_response():
    return HttpResponseForbidden('Link de download inválido ou expirado. Gere outro no SpaceGames.', content_type='text/plain; charset=utf-8', headers={'Cache-Control': 'private, no-store'})


@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def reviews_api(request, jogo_id):
    jogo = get_object_or_404(Jogo, id=jogo_id)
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
