"""Public display metadata. The snapshot contains no ROM identifiers or download links."""

import json
import unicodedata
from collections import Counter
from functools import lru_cache
from urllib.parse import urlencode

from django.conf import settings
from django.templatetags.static import static


def normalized(value):
    return ''.join(char for char in unicodedata.normalize('NFKD', value.casefold())
                   if not unicodedata.combining(char))


@lru_cache(maxsize=1)
def catalog_snapshot():
    path = settings.BASE_DIR / 'games' / 'fixtures' / 'retro-showcase.json'
    rows = json.loads(path.read_text(encoding='utf-8'))
    entries = {}
    for number, (title, slug, platform, platform_name, category, category_name, cover, region) in enumerate(rows, 1):
        image = ('https://drive.google.com/thumbnail?' + urlencode({'id': cover, 'sz': 'w400'})
                 if cover else static('img/default_game.svg'))
        entries[slug] = {
            'id': -number, 'titulo': title, 'slug_retro': slug, 'plataforma_slug': platform,
            'plataforma_nome': platform_name, 'categoria_slug': category, 'categoria_nome': category_name,
            'imagem_url_publica': image, 'regiao': region, 'showcase_only': True, 'download_disponivel': False,
            'gratuito': False, 'preco': 0, 'destaque': False, 'descricao': '',
        }
    return entries


def filter_snapshot(query):
    platform = query.get('platform')
    category = query.get('category')
    name = normalized(query.get('q', '').strip())
    region = normalized(query.get('region', '').strip())
    return [
        entry for entry in catalog_snapshot().values()
        if (not platform or entry['plataforma_slug'] == platform)
        and (not category or entry['categoria_slug'] == category)
        and (not name or name in normalized(entry['titulo']))
        and (not region or region in normalized(entry['regiao']))
    ]


def snapshot_platform_counts():
    return Counter(entry['plataforma_slug'] for entry in catalog_snapshot().values())


def snapshot_categories():
    categories = {entry['categoria_slug']: entry['categoria_nome'] for entry in catalog_snapshot().values()
                  if entry['categoria_slug']}
    return [{'slug': slug, 'nome': name} for slug, name in sorted(categories.items(), key=lambda pair: pair[1])]
