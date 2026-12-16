"""
Space_Games - Models do Django
Define todas as tabelas do banco de dados usando Django ORM
"""

from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.templatetags.static import static
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator


def validate_retro_captures(captures):
    if not isinstance(captures, list) or len(captures) > 7:
        raise ValidationError('Informe até sete capturas como uma lista.')
    validate_url = URLValidator(schemes=['https'])
    for capture in captures:
        if not isinstance(capture, dict) or not isinstance(capture.get('url'), str) or not (
            isinstance(capture.get('alt'), str) and 0 < len(capture['alt'].strip()) <= 160
        ):
            raise ValidationError('Cada captura precisa de uma URL HTTPS e um texto alternativo.')
        validate_url(capture['url'])


RETRO_FORMATS = (
    'ISO', 'CSO', 'CHD', 'PBP', 'BIN', 'CUE', 'IMG', 'ROM', 'NES', 'SFC', 'SMC', 'GB', 'GBC',
    'GBA', 'NDS', 'ZIP', '7Z', 'RAR', 'MD', 'SMS', 'GG', 'PCE', 'WS', 'WSC',
)

class Cliente(models.Model):
    nome = models.CharField(max_length=100)
    cpf = models.CharField(max_length=11, unique=True)
    email = models.EmailField()
    telefone = models.CharField(max_length=20)
    endereco = models.TextField()
    def __str__(self):
        return self.nome

class Categoria(models.Model):
    
    """Categorias de jogos (Ação, RPG, Esporte, etc.)"""
    nome = models.CharField(max_length=100, unique=True, verbose_name='Nome')
    icone = models.CharField(
        max_length=50, blank=True, default='🎮',
        verbose_name='Ícone (emoji)'
    )
    slug = models.SlugField(max_length=100, unique=True, blank=True)

    class Meta:
        verbose_name = 'Categoria'
        verbose_name_plural = 'Categorias'
        ordering = ['nome']

    def __str__(self):
        return self.nome

    def save(self, *args, **kwargs):
        # Gera slug automaticamente a partir do nome
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.nome)
        super().save(*args, **kwargs)


class Plataforma(models.Model):
    nome = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(unique=True)
    descricao = models.TextField(blank=True)
    imagem_url = models.URLField(blank=True)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return self.nome


class JogoQuerySet(models.QuerySet):
    def pc(self):
        return self.filter(plataforma__isnull=True)

    def retro(self):
        return self.filter(plataforma__isnull=False, publicado_retro=True, slug_retro__isnull=False).exclude(licenca='')

    def publicos(self):
        return self.pc() | self.retro()


class Jogo(models.Model):
    """Tabela principal de jogos"""
    titulo = models.CharField(max_length=200, verbose_name='Título')
    plataforma = models.ForeignKey(Plataforma, null=True, blank=True, on_delete=models.PROTECT, related_name='jogos')
    slug_retro = models.SlugField(max_length=200, unique=True, null=True, blank=True)
    publicado_retro = models.BooleanField(default=False)
    licenca = models.CharField(max_length=240, blank=True)
    regiao = models.CharField(max_length=80, blank=True)
    idioma = models.CharField(max_length=80, blank=True)
    tamanho_bytes = models.PositiveBigIntegerField(null=True, blank=True)
    formato = models.CharField(max_length=3, blank=True, choices=[(value, value) for value in RETRO_FORMATS])
    retro_drive_key = models.CharField(max_length=240, unique=True, null=True, blank=True, editable=False)
    requisitos_minimos = models.TextField(blank=True)
    requisitos_recomendados = models.TextField(blank=True)
    instrucoes = models.TextField(blank=True)
    capturas_retro = models.JSONField(default=list, blank=True, validators=[validate_retro_captures])
    arquivo_drive_id = models.CharField(max_length=160, unique=True, null=True, blank=True, editable=False)
    arquivo_drive_md5 = models.CharField(max_length=32, blank=True, editable=False)
    objects = JogoQuerySet.as_manager()
    descricao = models.TextField(verbose_name='Descrição')
    preco = models.DecimalField(
        max_digits=8, decimal_places=2,
        default=0.00, verbose_name='Preço (R$)'
    )
    gratuito = models.BooleanField(
        default=False, verbose_name='Gratuito'
    )
    destaque = models.BooleanField(
        default=False, verbose_name='Em Destaque'
    )
    imagem = models.ImageField(
        upload_to='jogos/', blank=True, null=True,
        verbose_name='Imagem de Capa'
    )
    imagem_url = models.URLField(
        blank=True, null=True,
        verbose_name='URL da Imagem (alternativa)'
    )
    arquivo_instalacao = models.FileField(
    upload_to='downloads/',
    blank=True,
    null=True,
    verbose_name='Arquivo para Download'
    )

    link_download = models.URLField(
        blank=True,
        null=True,
        verbose_name='Link Externo de Download'
    )

    categoria = models.ForeignKey(
        Categoria,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='jogos',
        verbose_name='Categoria'
    )
    
    desenvolvedor = models.CharField(
        max_length=200, blank=True, verbose_name='Desenvolvedor'
    )
    ano_lancamento = models.IntegerField(
        null=True, blank=True, verbose_name='Ano de Lançamento'
    )
    avaliacao = models.DecimalField(
        max_digits=3, decimal_places=1,
        default=0.0, verbose_name='Avaliação (0-5)'
    )
    data_criacao = models.DateTimeField(
        default=timezone.now, verbose_name='Data de Criação'
    )
    estoque = models.PositiveIntegerField(
        default=0
    )
    estoque_minimo = models.PositiveIntegerField(
        default=5
    )
    class Meta:
        verbose_name = 'Jogo'
        verbose_name_plural = 'Jogos'
        ordering = ['-data_criacao']

    def __str__(self):
        return self.titulo

    def clean(self):
        from .drive_download import drive_file
        if self.plataforma_id and self.publicado_retro and not (
            self.slug_retro and self.licenca.strip() and (
                self.arquivo_instalacao or (drive_file(self.link_download) and not self.retro_drive_key)
                or (self.pk and self.versoes_retro.filter(status='approved', disponivel=True).exists())
            )
        ):
            raise ValidationError('Para publicar um jogo retrô, informe o slug, a licença e um arquivo válido.')

    def get_imagem_url(self):
        """Retorna URL da imagem (arquivo ou URL externa)"""
        if self.imagem:
            return self.imagem.url
        if self.imagem_url:
            return self.imagem_url
        return static('img/default_game.svg')

    def get_preco_display(self):
        """Retorna preço formatado"""
        if self.gratuito:
            return 'Grátis'
        return f'R$ {self.preco:.2f}'.replace('.', ',')


class Favorito(models.Model):
    """Tabela de jogos favoritos por usuário"""
    usuario = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name='favoritos', verbose_name='Usuário'
    )
    jogo = models.ForeignKey(
        Jogo, on_delete=models.CASCADE,
        related_name='favoritos', verbose_name='Jogo'
    )
    data_adicionado = models.DateTimeField(
        auto_now_add=True, verbose_name='Data Adicionado'
    )

    class Meta:
        verbose_name = 'Favorito'
        verbose_name_plural = 'Favoritos'
        # Garante que um usuário não pode favoritar o mesmo jogo duas vezes
        unique_together = ['usuario', 'jogo']
        ordering = ['-data_adicionado']

    def __str__(self):
        return f'{self.usuario.username} → {self.jogo.titulo}'


class Avaliacao(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='avaliacoes')
    jogo = models.ForeignKey(Jogo, on_delete=models.CASCADE, related_name='avaliacoes')
    nota = models.PositiveSmallIntegerField()
    comentario = models.TextField(blank=True)
    data_criacao = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-data_criacao']
        unique_together = ['usuario', 'jogo']

    def __str__(self):
        return f'{self.usuario.username} → {self.jogo.titulo}: {self.nota}/5'


class Carrinho(models.Model):
    """Tabela do carrinho de compras"""
    usuario = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name='carrinho', verbose_name='Usuário'
    )
    jogo = models.ForeignKey(
        Jogo, on_delete=models.CASCADE,
        related_name='carrinho', verbose_name='Jogo'
    )
    quantidade = models.PositiveIntegerField(
        default=1, verbose_name='Quantidade'
    )
    data_adicionado = models.DateTimeField(
        auto_now_add=True, verbose_name='Data Adicionado'
    )

    class Meta:
        verbose_name = 'Item do Carrinho'
        verbose_name_plural = 'Itens do Carrinho'
        unique_together = ['usuario', 'jogo']
        ordering = ['-data_adicionado']

    def __str__(self):
        return f'Carrinho de {self.usuario.username}: {self.jogo.titulo}'

    def get_subtotal(self):
        """Calcula subtotal do item"""
        return self.jogo.preco * self.quantidade


class Biblioteca(models.Model):
    """Tabela da biblioteca de jogos comprados/adquiridos"""
    usuario = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name='biblioteca', verbose_name='Usuário'
    )
    jogo = models.ForeignKey(
        Jogo, on_delete=models.CASCADE,
        related_name='biblioteca', verbose_name='Jogo'
    )
    data_compra = models.DateTimeField(
        default=timezone.now, verbose_name='Data da Compra'
    )
    preco_pago = models.DecimalField(
        max_digits=8, decimal_places=2,
        default=0.00, verbose_name='Preço Pago'
    )

    class Meta:
        verbose_name = 'Jogo na Biblioteca'
        verbose_name_plural = 'Jogos na Biblioteca'
        unique_together = ['usuario', 'jogo']
        ordering = ['-data_compra']

    def __str__(self):
        return f'Biblioteca de {self.usuario.username}: {self.jogo.titulo}'

class Venda(models.Model):

    cliente = models.ForeignKey(
        Cliente,
        on_delete=models.PROTECT
    )

    usuario = models.ForeignKey(
        User,
        on_delete=models.PROTECT
    )

    data = models.DateTimeField(
        auto_now_add=True
    )

    valor_total = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0
    )

    def __str__(self):
        return f"Venda #{self.id}"

class ItemVenda(models.Model):

    venda = models.ForeignKey(
        Venda,
        on_delete=models.CASCADE
    )

    jogo = models.ForeignKey(
        Jogo,
        on_delete=models.PROTECT
    )

    quantidade = models.PositiveIntegerField()

    preco_unitario = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    def save(self, *args, **kwargs):

        # venda nova
        if not self.pk:

            if self.jogo.estoque < self.quantidade:
                raise ValueError(
                    f'Estoque insuficiente para {self.jogo.titulo}'
                )

            self.jogo.estoque -= self.quantidade
            self.jogo.save()

        super().save(*args, **kwargs)

        total = 0

        for item in self.venda.itemvenda_set.all():
            total += (
                item.preco_unitario *
                item.quantidade
            )

        self.venda.valor_total = total
        self.venda.save()

    def __str__(self):
        return f'{self.jogo.titulo} ({self.quantidade})'
    
class Perfil(models.Model):

    TIPOS = [
        ('ADMIN', 'Administrador'),
        ('FUNCIONARIO', 'Funcionário'),
    ]

    usuario = models.OneToOneField(
        User,
        on_delete=models.CASCADE
    )

    tipo = models.CharField(
        max_length=20,
        choices=TIPOS,
        default='FUNCIONARIO'
    )

    def __str__(self):
        return f'{self.usuario.username} - {self.tipo}'


class AccountAvatar(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    image = models.BinaryField()

    pilot = models.SlugField(max_length=32, blank=True)
    banner = models.BinaryField(blank=True, default=bytes)
    bio = models.CharField(max_length=500, blank=True)
    password_changed_at = models.DateTimeField(null=True, blank=True)


class DownloadRegistro(models.Model):
    usuario = models.ForeignKey(User, on_delete=models.CASCADE, related_name='downloads')
    jogo = models.ForeignKey(Jogo, on_delete=models.SET_NULL, null=True)
    titulo = models.CharField(max_length=200)
    plataforma = models.ForeignKey(Plataforma, on_delete=models.SET_NULL, null=True)
    area = models.CharField(max_length=5)
    data = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-data', '-id']
        indexes = [models.Index(fields=['usuario', '-data'])]


class Emulador(models.Model):
    nome = models.CharField(max_length=60, unique=True)
    site = models.URLField()
    guia = models.URLField()
    sistemas = models.CharField(max_length=120)
    plataformas = models.ManyToManyField(Plataforma, blank=True)

    class Meta:
        ordering = ['nome']

    def __str__(self):
        return self.nome


class ImportacaoRetro(models.Model):
    raiz = models.CharField(max_length=160)
    inicio = models.DateTimeField(auto_now_add=True)
    fim = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=12, default='running')
    pastas_lidas = models.PositiveIntegerField(default=0)
    arquivos_lidos = models.PositiveIntegerField(default=0)
    resumo = models.JSONField(default=dict, blank=True)
    erros = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ['-inicio']


class ArquivoRetroDrive(models.Model):
    drive_id = models.CharField(max_length=160, primary_key=True)
    raiz = models.CharField(max_length=160, db_index=True)
    caminho = models.TextField()
    nome = models.CharField(max_length=512)
    mime = models.CharField(max_length=160, blank=True)
    tamanho = models.PositiveBigIntegerField(null=True, blank=True)
    checksum = models.CharField(max_length=64, blank=True)
    modificado = models.CharField(max_length=40, blank=True)
    resource_key = models.CharField(max_length=160, blank=True)
    tipo = models.CharField(max_length=24)
    plataforma = models.ForeignKey(Plataforma, null=True, blank=True, on_delete=models.SET_NULL)
    visibilidade_publica = models.BooleanField(default=False)
    pode_baixar = models.BooleanField(default=False)
    presente = models.BooleanField(default=True)
    visto_em = models.ForeignKey(ImportacaoRetro, null=True, on_delete=models.SET_NULL)

    class Meta:
        ordering = ['caminho', 'nome']

    def __str__(self):
        return self.nome


class VersaoRetro(models.Model):
    jogo = models.ForeignKey(Jogo, on_delete=models.CASCADE, related_name='versoes_retro')
    chave = models.CharField(max_length=64, unique=True)
    nome_original = models.CharField(max_length=512)
    regiao = models.CharField(max_length=80, blank=True)
    idioma = models.CharField(max_length=80, blank=True)
    revisao = models.CharField(max_length=80, blank=True)
    formato = models.CharField(max_length=3, blank=True)
    tamanho = models.PositiveBigIntegerField(null=True)
    arquivos = models.ManyToManyField(ArquivoRetroDrive, related_name='versoes')
    status = models.CharField(max_length=12, default='pending', choices=[
        ('pending', 'Pendente'), ('approved', 'Aprovada'), ('rejected', 'Rejeitada'),
    ])
    licenca = models.CharField(max_length=240, blank=True)
    fonte_licenca = models.URLField(blank=True)
    disponivel = models.BooleanField(default=False)
    integridade = models.CharField(max_length=130, blank=True)
    integridade_confirmada = models.BooleanField(default=False)
    download_liberado = models.BooleanField(default=False)
    pacote_verificado = models.CharField(max_length=160, blank=True, editable=False)
    pacote_drive_url = models.URLField(blank=True, editable=False)
    assinatura = models.CharField(max_length=64, blank=True)

    class Meta:
        ordering = ['nome_original', 'pk']

    def __str__(self):
        return self.nome_original

    def clean(self):
        if self.status == 'approved' and not (
            self.disponivel and self.licenca.strip() and self.fonte_licenca
            and (not self.integridade or self.integridade_confirmada)
        ):
            raise ValidationError('A aprovação exige arquivos disponíveis, integridade verificada e uma licença com fonte verificável.')


class ArteRetroDrive(models.Model):
    arquivo = models.OneToOneField(ArquivoRetroDrive, on_delete=models.CASCADE)
    jogo = models.ForeignKey(Jogo, null=True, blank=True, on_delete=models.SET_NULL, related_name='artes_drive')
    tipo = models.CharField(max_length=24)
    aprovado = models.BooleanField(default=False)
    licenca = models.CharField(max_length=240, blank=True)
    fonte_licenca = models.URLField(blank=True)

    def clean(self):
        if self.aprovado and not (self.arquivo.presente and self.arquivo.visibilidade_publica
                                 and self.licenca.strip() and self.fonte_licenca):
            raise ValidationError('A aprovação exige imagem pública, licença e uma fonte verificável.')


class ExperienceAward(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    action = models.CharField(max_length=12)
    reference = models.CharField(max_length=32)
    points = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["user", "action", "reference"], name="unique_experience_award"),
        ]
