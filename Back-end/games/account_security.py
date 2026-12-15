from django.contrib.auth.forms import SetPasswordForm
from django.contrib.auth.models import User
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer, TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from rest_framework_simplejwt.utils import get_md5_hash_password

from .models import AccountAvatar


def issue_token(user):
    token = RefreshToken.for_user(user)
    token['password_version'] = get_md5_hash_password(user.password)
    token['session_id'] = token['jti']
    return token


def check_password_version(user, token):
    version = token.get('password_version')
    if version is None:
        invalid = AccountAvatar.objects.filter(user=user, password_changed_at__isnull=False).exists()
    else:
        invalid = not constant_time_compare(version, get_md5_hash_password(user.password))
    if invalid:
        raise AuthenticationFailed('Sua senha mudou. Entre novamente.')


class AccountAuthentication(JWTAuthentication):
    def get_user(self, validated_token):
        user = super().get_user(validated_token)
        check_password_version(user, validated_token)
        if session_id := validated_token.get('session_id'):
            if BlacklistedToken.objects.filter(token__jti=session_id).exists():
                raise AuthenticationFailed('A sessão foi encerrada. Entre novamente.')
        return user


class AccountTokenPairSerializer(TokenObtainPairSerializer):
    default_error_messages = {
        'no_active_account': 'Usuário, e-mail ou senha inválidos.',
    }

    def validate(self, attrs):
        identifier = attrs[self.username_field].strip()
        if '@' in identifier and not User.objects.filter(username=identifier).exists():
            matches = list(User.objects.filter(email__iexact=identifier).values_list('username', flat=True)[:2])
            if len(matches) == 1:
                identifier = matches[0]
        return super().validate({**attrs, self.username_field: identifier})

    @classmethod
    def get_token(cls, user):
        return issue_token(user)


class AccountTokenRefreshSerializer(TokenRefreshSerializer):
    def validate(self, attrs):
        token = self.token_class(attrs['refresh'])
        user = User.objects.filter(pk=token.get('user_id'), is_active=True).first()
        if not user:
            raise AuthenticationFailed('Conta indisponível.')
        check_password_version(user, token)
        return super().validate(attrs)


def mark_password_change(user):
    AccountAvatar.objects.update_or_create(user=user, defaults={'password_changed_at': timezone.now()})


class AccountResetPasswordForm(SetPasswordForm):
    @transaction.atomic
    def save(self, commit=True):
        if commit:
            User.objects.select_for_update().get(pk=self.user.pk)
        user = super().save(commit)
        if commit:
            mark_password_change(user)
        return user
