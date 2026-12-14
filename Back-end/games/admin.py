import os

from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Count, Sum
from django.shortcuts import redirect
from django.urls import path, reverse
from django.views.decorators.http import require_POST
from .models import (
    Categoria,
    Jogo,
    Favorito,
    Carrinho,
    Biblioteca,
    Cliente,
    Venda,
    ItemVenda,
    Perfil,
    Avaliacao, Plataforma, DownloadRegistro, Emulador, ArquivoRetroDrive, ArteRetroDrive, ImportacaoRetro, VersaoRetro
)


@admin.register(Perfil)
class PerfilAdmin(admin.ModelAdmin):
    list_display = ['usuario', 'tipo']
    list_filter = ['tipo']


@admin.register(Cliente)
class ClienteAdmin(admin.ModelAdmin):
    list_display = ['nome', 'cpf', 'email', 'telefone']
    search_fields = ['nome', 'cpf', 'email']


@admin.register(Venda)
class VendaAdmin(admin.ModelAdmin):
    list_display = ['id', 'cliente', 'usuario', 'valor_total', 'data']
    list_filter = ['data']
    search_fields = ['cliente__nome']


@admin.register(ItemVenda)
class ItemVendaAdmin(admin.ModelAdmin):
    list_display = [
        'venda',
        'jogo',
        'quantidade',
        'preco_unitario'
    ]


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ['nome', 'icone', 'slug', 'total_jogos']
    prepopulated_fields = {'slug': ('nome',)}
    search_fields = ['nome']

    def total_jogos(self, obj):
        return obj.jogos.count()

    total_jogos.short_description = 'Total de Jogos'


@admin.register(Jogo)
class JogoAdmin(admin.ModelAdmin):
    list_display = [
        'titulo',
        'categoria',
        'preco',
        'gratuito',
        'destaque',
        'avaliacao',
        'data_criacao'
    ]

    list_filter = [
        'gratuito',
        'destaque',
        'categoria',
        'plataforma',
        'publicado_retro',
    ]

    search_fields = [
        'titulo',
        'descricao',
        'desenvolvedor'
    ]

    list_editable = [
        'gratuito',
        'destaque',
        'preco'
    ]

    readonly_fields = [
        'data_criacao'
    ]
    actions = ('publicar_retro_validado', 'despublicar_retro')

    @admin.action(description='Publicar jogos Retro revisados')
    def publicar_retro_validado(self, request, queryset):
        total = 0
        for game in queryset.filter(plataforma__isnull=False):
            game.publicado_retro = True
            try:
                game.full_clean()
            except ValidationError:
                self.message_user(request, f'{game.titulo}: licença, slug ou arquivo autorizado pendente.', messages.WARNING)
                continue
            game.save(update_fields=['publicado_retro'])
            total += 1
        self.message_user(request, f'{total} jogo(s) publicado(s).', messages.SUCCESS)

    @admin.action(description='Despublicar jogos Retro selecionados')
    def despublicar_retro(self, request, queryset):
        count = queryset.filter(plataforma__isnull=False).update(publicado_retro=False)
        self.message_user(request, f'{count} jogo(s) despublicado(s).', messages.SUCCESS)

    fieldsets = (
        ('Informações Básicas', {
            'fields': (
                'titulo',
                'descricao',
                'categoria',
                'desenvolvedor',
                'ano_lancamento'
            )
        }),

        ('Preço e Disponibilidade', {
            'fields': (
                'preco',
                'gratuito',
                'destaque'
            )
        }),

        ('Mídia e Download', {
            'fields': (
                'imagem',
                'imagem_url',
                'arquivo_instalacao',
                'link_download',
                'tamanho_bytes',
                'instrucoes',
            )
        }),

        ('Avaliação', {
            'fields': (
                'avaliacao',
            )
        }),
        ('Catálogo Retro', {
            'fields': ('plataforma', 'slug_retro', 'publicado_retro', 'licenca', 'regiao', 'idioma',
                       'formato', 'capturas_retro'),
        }),
        ('Requisitos de PC', {
            'fields': ('requisitos_minimos', 'requisitos_recomendados'),
        }),

        ('Datas', {
            'fields': (
                'data_criacao',
            ),
            'classes': ('collapse',)
        }),
    )


@admin.register(Favorito)
class FavoritoAdmin(admin.ModelAdmin):
    list_display = [
        'usuario',
        'jogo',
        'data_adicionado'
    ]

    list_filter = [
        'data_adicionado'
    ]

    search_fields = [
        'usuario__username',
        'jogo__titulo'
    ]


@admin.register(Avaliacao)
class AvaliacaoAdmin(admin.ModelAdmin):
    list_display = ['jogo', 'usuario', 'nota', 'data_criacao']
    list_filter = ['nota', 'data_criacao']
    search_fields = ['jogo__titulo', 'usuario__username', 'comentario']


@admin.register(Carrinho)
class CarrinhoAdmin(admin.ModelAdmin):
    list_display = [
        'usuario',
        'jogo',
        'quantidade',
        'data_adicionado'
    ]

    list_filter = [
        'data_adicionado'
    ]

    search_fields = [
        'usuario__username',
        'jogo__titulo'
    ]


@admin.register(Biblioteca)
class BibliotecaAdmin(admin.ModelAdmin):
    list_display = [
        'usuario',
        'jogo',
        'preco_pago',
        'data_compra'
    ]

    list_filter = [
        'data_compra'
    ]

    search_fields = [
        'usuario__username',
        'jogo__titulo'
    ]

    readonly_fields = [
        'data_compra'
    ]


@admin.register(Plataforma)
class PlataformaAdmin(admin.ModelAdmin):
    list_display = ('nome', 'slug')
    prepopulated_fields = {'slug': ('nome',)}


@admin.register(Emulador)
class EmuladorAdmin(admin.ModelAdmin):
    list_display = ('nome', 'sistemas', 'site')
    filter_horizontal = ('plataformas',)


@admin.register(DownloadRegistro)
class DownloadRegistroAdmin(admin.ModelAdmin):
    list_display = ('titulo', 'usuario', 'area', 'plataforma', 'data')
    list_filter = ('area', 'plataforma', 'data')
    readonly_fields = ('usuario', 'jogo', 'titulo', 'plataforma', 'area', 'data')

    def has_add_permission(self, request):
        return False


class ReadOnlyImportAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(ArquivoRetroDrive)
class ArquivoRetroDriveAdmin(ReadOnlyImportAdmin):
    list_display = ('nome', 'tipo', 'plataforma', 'tamanho', 'visibilidade_publica', 'pode_baixar', 'presente')
    list_filter = ('tipo', 'plataforma', 'visibilidade_publica', 'pode_baixar', 'presente')
    search_fields = ('nome', 'caminho', 'drive_id')


@admin.register(VersaoRetro)
class VersaoRetroAdmin(admin.ModelAdmin):
    list_display = ('nome_original', 'jogo', 'formato', 'status', 'disponivel', 'integridade')
    list_select_related = ('jogo',)
    list_filter = ('status', 'formato', 'disponivel', 'jogo__plataforma')
    search_fields = ('nome_original', 'jogo__titulo')
    readonly_fields = ('chave', 'jogo', 'nome_original', 'regiao', 'idioma', 'revisao', 'formato', 'tamanho',
                       'arquivos', 'disponivel', 'integridade', 'assinatura')
    actions = ('aprovar_licenciadas', 'desativar_versoes')

    def has_add_permission(self, request):
        return False

    @admin.action(description='Aprovar versões com licença e acesso verificados')
    def aprovar_licenciadas(self, request, queryset):
        count = 0
        for version in queryset:
            version.status = 'approved'
            try:
                version.full_clean(exclude=['arquivos'])
            except ValidationError as error:
                self.message_user(request, f'{version.nome_original}: {error.messages[0]}', messages.WARNING)
                continue
            version.save(update_fields=['status'])
            count += 1
        self.message_user(request, f'{count} versão(ões) aprovada(s).', messages.SUCCESS)

    @admin.action(description='Desativar downloads das versões selecionadas')
    def desativar_versoes(self, request, queryset):
        queryset.update(status='rejected')


@admin.register(ArteRetroDrive)
class ArteRetroDriveAdmin(admin.ModelAdmin):
    list_display = ('arquivo', 'jogo', 'tipo', 'aprovado')
    list_select_related = ('arquivo', 'jogo')
    list_filter = ('tipo', 'aprovado')
    search_fields = ('arquivo__nome', 'jogo__titulo')
    readonly_fields = ('arquivo',)
    autocomplete_fields = ('jogo',)

    def has_add_permission(self, request):
        return False


@admin.register(ImportacaoRetro)
class ImportacaoRetroAdmin(ReadOnlyImportAdmin):
    list_display = ('inicio', 'fim', 'status', 'pastas_lidas', 'arquivos_lidos')
    change_list_template = 'admin/games/importacaoretro/change_list.html'

    def get_urls(self):
        return [path('solicitar/', self.admin_site.admin_view(require_POST(self.enqueue)), name='retro_import_enqueue'),
                *super().get_urls()]

    def enqueue(self, request):
        if not request.user.has_perm('games.add_importacaoretro'):
            raise PermissionDenied
        root = os.getenv('RETRO_DRIVE_FOLDER_ID', '1RnZOBb9skavqEgfwhLOjj8pKTOhTUJWi')
        if not ImportacaoRetro.objects.filter(raiz=root, status__in=['queued', 'running']).exists():
            ImportacaoRetro.objects.create(raiz=root, status='queued')
            self.message_user(request, 'Sincronização colocada na fila.', messages.SUCCESS)
        return redirect(reverse('admin:games_importacaoretro_changelist'))

    def changelist_view(self, request, extra_context=None):
        files = ArquivoRetroDrive.objects.filter(presente=True).exclude(tipo='folder')
        stats = files.aggregate(total=Count('pk'), known_bytes=Sum('tamanho', default=0))
        games = Jogo.objects.filter(retro_drive_key__isnull=False)
        stats.update(jogos=games.count(), plataformas=games.values('plataforma').distinct().count(),
                     artes=files.filter(tipo='image').count(), sem_tamanho=files.filter(tamanho__isnull=True).count(),
                     publicados=games.retro().count(), pendentes=games.exclude(pk__in=games.retro()).count(),
                     incompletos=VersaoRetro.objects.exclude(integridade='').filter(integridade_confirmada=False).count(),
                     sem_capa=games.filter(imagem='', imagem_url__isnull=True).exclude(
                        artes_drive__tipo='cover', artes_drive__aprovado=True).count(),
                     downloads=DownloadRegistro.objects.filter(area='retro').count())
        return super().changelist_view(request, extra_context={
            **(extra_context or {}), 'retro_stats': stats, 'retro_last': ImportacaoRetro.objects.first(),
            'can_enqueue': request.user.has_perm('games.add_importacaoretro'),
        })
