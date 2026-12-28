from io import BytesIO
from urllib.parse import urlencode
from django.conf import settings

from PIL import Image, ImageOps
from rest_framework import serializers
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils.text import slugify
from .drive_download import drive_file
from .models import Jogo, Cliente, Venda, Avaliacao
from .services import preview_drive_files_available


class JogoSerializer(serializers.ModelSerializer):
    categoria_nome = serializers.SerializerMethodField()
    imagem_url_publica = serializers.SerializerMethodField()
    download_disponivel = serializers.SerializerMethodField()
    download_status = serializers.SerializerMethodField()
    nota_media_comunidade = serializers.SerializerMethodField()
    avaliacoes_count = serializers.SerializerMethodField()
    plataforma_slug = serializers.CharField(source='plataforma.slug', read_only=True, default=None)
    plataforma_nome = serializers.CharField(source='plataforma.nome', read_only=True, default=None)
    slug_pc = serializers.SerializerMethodField()
    versoes = serializers.SerializerMethodField()
    banner_retro = serializers.SerializerMethodField()
    preview_only = serializers.SerializerMethodField()

    def get_preview_only(self, obj):
        return bool(self.context.get('retro_preview') and not self.context.get('retro_preview_downloads'))

    def get_slug_pc(self, obj):
        return f'{slugify(obj.titulo) or "jogo"}-{obj.pk}' if not obj.plataforma_id else None

    def get_download_disponivel(self, obj):
        if self.get_preview_only(obj):
            return False
        if obj.retro_drive_key:
            return bool(self._versions(obj)) if self.context.get('retro_detail') else False
        if obj.plataforma_id and not settings.RETRO_DOWNLOADS_ENABLED:
            return False
        return self._pc_download_status(obj) != 'unavailable'

    def _pc_download_status(self, obj):
        if obj.arquivo_instalacao and obj.arquivo_instalacao.storage.exists(obj.arquivo_instalacao.name):
            return 'verified'
        return 'external' if drive_file(obj.link_download) else 'unavailable'

    def get_download_status(self, obj):
        if self.get_preview_only(obj):
            return 'unavailable'
        if obj.retro_drive_key:
            return 'verified' if self.get_download_disponivel(obj) else 'unavailable'
        if obj.plataforma_id and not settings.RETRO_DOWNLOADS_ENABLED:
            return 'unavailable'
        return self._pc_download_status(obj)

    def get_nota_media_comunidade(self, obj):
        return getattr(obj, 'nota_media_comunidade', None)

    def get_avaliacoes_count(self, obj):
        return getattr(obj, 'avaliacoes_total', 0)

    def _versions(self, obj):
        cache = getattr(self, '_version_cache', None)
        if cache is None:
            self._version_cache = cache = {}
        if obj.pk in cache:
            return cache[obj.pk]
        result = []
        local_downloads = self.context.get('retro_preview_downloads')
        versions = obj.versoes_retro.prefetch_related('arquivos')
        if local_downloads:
            versions = versions.exclude(status='rejected')
        else:
            versions = versions.filter(status='approved', disponivel=True)
            if not settings.RETRO_DOWNLOADS_ENABLED:
                versions = versions.filter(download_liberado=True)
        for version in versions:
            files = sorted(version.arquivos.all(), key=lambda f: (f.nome, f.drive_id))
            if local_downloads and not preview_drive_files_available(files):
                continue
            if not local_downloads and not (version.licenca.strip() and version.fonte_licenca and files
                    and (not version.integridade or version.integridade_confirmada)
                    and all(f.presente and f.visibilidade_publica and f.pode_baixar for f in files)):
                continue
            result.append({
                'id': version.pk, 'nome_original': version.nome_original, 'regiao': version.regiao,
                'idioma': version.idioma, 'revisao': version.revisao, 'formato': version.formato,
                'tamanho': version.tamanho, 'licenca': version.licenca, 'fonte_licenca': version.fonte_licenca,
                'arquivos': [{'indice': index, 'nome': version.pacote_verificado or file.nome,
                              'tamanho': None if version.pacote_verificado else file.tamanho}
                             for index, file in enumerate(files, 1)],
            })
        cache[obj.pk] = result
        return result

    def get_versoes(self, obj):
        return self._versions(obj) if (
            obj.retro_drive_key and self.context.get('retro_detail')
            and not self.get_preview_only(obj)
        ) else []

    @staticmethod
    def _drive_image(obj, kind, size, preview=False):
        if not obj.retro_drive_key:
            return None
        if preview and kind == 'cover':
            art = next(iter(getattr(obj, 'preview_covers', ())), None)
        else:
            art = obj.artes_drive.filter(tipo=kind, aprovado=True, arquivo__presente=True, arquivo__visibilidade_publica=True
                                         ).exclude(licenca='').exclude(fonte_licenca='').select_related('arquivo').first()
        if not art:
            return None
        params = {'id': art.arquivo_id, 'sz': f'w{size}'}
        if art.arquivo.resource_key:
            params['resourcekey'] = art.arquivo.resource_key
        return 'https://drive.google.com/thumbnail?' + urlencode(params)

    def get_banner_retro(self, obj):
        return self._drive_image(obj, 'banner', 1200) if self.context.get('retro_detail') else None

    def get_categoria_nome(self, obj):
        return obj.categoria.nome if obj.categoria else None

    def get_imagem_url_publica(self, obj):
        imagem = (obj.imagem_url or self._drive_image(obj, 'cover', 400, bool(self.context.get('retro_preview')))) if not obj.imagem else None
        imagem = imagem or obj.get_imagem_url()
        request = self.context.get('request')
        if request and imagem.startswith('/'):
            return request.build_absolute_uri(imagem)
        return imagem

    class Meta:
        model = Jogo
        exclude = ['arquivo_drive_id', 'arquivo_drive_md5', 'retro_drive_key']
        extra_kwargs = {
            'link_download': {'write_only': True},
            'arquivo_instalacao': {'write_only': True},
            'publicado_retro': {'read_only': True},
            'plataforma': {'read_only': True},
            'slug_retro': {'read_only': True},
            'licenca': {'read_only': True},
            'capturas_retro': {'read_only': True},
        }


class RegistrationSerializer(serializers.ModelSerializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password_confirm = serializers.CharField(write_only=True, required=False, trim_whitespace=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'password', 'password_confirm']

    def validate(self, attrs):
        confirmation = attrs.pop('password_confirm', attrs['password'])
        if confirmation != attrs['password']:
            raise serializers.ValidationError({'password_confirm': 'As senhas devem ser iguais.'})
        user = User(
            username=attrs['username'], email=attrs['email'],
            first_name=attrs.get('first_name', ''),
        )
        try:
            validate_password(attrs['password'], user=user)
        except ValidationError as error:
            raise serializers.ValidationError({'password': error.messages})
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class ClienteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Cliente
        fields = '__all__'


class VendaSerializer(serializers.ModelSerializer):
    class Meta:
        model = Venda
        fields = '__all__'


class AvaliacaoSerializer(serializers.ModelSerializer):
    usuario_nome = serializers.CharField(source='usuario.username', read_only=True)

    class Meta:
        model = Avaliacao
        fields = ['id', 'jogo', 'usuario', 'usuario_nome', 'nota', 'comentario', 'data_criacao']
        read_only_fields = ['usuario']


class AccountUpdateSerializer(serializers.Serializer):
    first_name = serializers.CharField(max_length=150, required=False, allow_blank=True)
    avatar = serializers.FileField(required=False)
    pilot_id = serializers.SlugField(max_length=32, required=False)
    remove_avatar = serializers.BooleanField(required=False, default=False)
    bio = serializers.CharField(max_length=500, required=False, allow_blank=True)
    banner = serializers.FileField(required=False)
    remove_banner = serializers.BooleanField(required=False, default=False)

    def validate(self, data):
        photo_actions = ('avatar' in data, 'pilot_id' in data, data.get('remove_avatar', False))
        if sum(photo_actions) > 1:
            raise serializers.ValidationError('Escolha uma ação para a foto do perfil.')
        if 'banner' in data and data.get('remove_banner'):
            raise serializers.ValidationError('Escolha uma ação para o banner.')
        return data

    def validate_avatar(self, upload):
        return self._profile_image(upload, (256, 256))

    def validate_banner(self, upload):
        return self._profile_image(upload, (1440, 480))

    @staticmethod
    def _profile_image(upload, dimensions):
        if upload.size > 5 * 1024 * 1024:
            raise serializers.ValidationError('A imagem deve ter até 5 MB.')
        try:
            with Image.open(upload, formats=['JPEG', 'PNG', 'WEBP']) as source:
                if source.width * source.height > 12_000_000:
                    raise serializers.ValidationError('A imagem deve ter até 12 megapixels.')
                image = ImageOps.exif_transpose(source)
                image.thumbnail(dimensions)
                output = BytesIO()
                image.convert('RGBA').save(output, format='WEBP', quality=85)
                return output.getvalue()
        except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
            raise serializers.ValidationError('Envie uma imagem válida em JPG, PNG ou WebP.') from error
