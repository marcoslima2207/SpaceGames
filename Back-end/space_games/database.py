import re

import dj_database_url
from django.core.exceptions import ImproperlyConfigured


def database_config(base_dir, environ):
    """PostgreSQL com TLS; SQLite fica disponível para desenvolvimento local."""
    url = environ.get('DATABASE_URL', '').strip()
    schema = environ.get('DATABASE_SCHEMA', '').strip()
    if not url:
        if environ.get('RENDER') == 'true' or schema:
            raise ImproperlyConfigured('Defina DATABASE_URL para o banco PostgreSQL.')
        return {'ENGINE': 'django.db.backends.sqlite3', 'NAME': base_dir / 'db.sqlite3'}

    config = dj_database_url.parse(
        url, conn_max_age=60, conn_health_checks=True, ssl_require=True,
    )
    if config['ENGINE'] != 'django.db.backends.postgresql':
        raise ImproperlyConfigured('DATABASE_URL deve apontar para PostgreSQL.')
    # Compatível com os poolers do Supabase e conexões PostgreSQL diretas.
    config['DISABLE_SERVER_SIDE_CURSORS'] = True
    config['OPTIONS']['prepare_threshold'] = None
    if schema:
        if not re.fullmatch(r'[a-z][a-z0-9_]{0,62}', schema) or schema in {
            'public', 'auth', 'storage', 'extensions', 'information_schema',
        } or schema.startswith('pg_'):
            raise ImproperlyConfigured('Use um schema privado, por exemplo spacegames.')
        config['OPTIONS']['options'] = f'-c search_path={schema}'
    return config
