from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.test import SimpleTestCase

from space_games.database import database_config


class DatabaseConfigTests(SimpleTestCase):
    def test_local_development_uses_sqlite(self):
        self.assertEqual(database_config(Path('.'), {})['ENGINE'], 'django.db.backends.sqlite3')

    def test_render_and_private_schema_require_connection(self):
        for env in [{'RENDER': 'true'}, {'DATABASE_SCHEMA': 'spacegames'}]:
            with self.subTest(env=env), self.assertRaises(ImproperlyConfigured):
                database_config(Path('.'), env)

    def test_supabase_session_pooler_uses_tls_and_private_schema(self):
        config = database_config(Path('.'), {
            'DATABASE_URL': 'postgresql://postgres.example:encoded%40password@pooler.supabase.com:5432/postgres',
            'DATABASE_SCHEMA': 'spacegames',
        })
        self.assertEqual(config['PASSWORD'], 'encoded@password')
        self.assertEqual(config['OPTIONS']['sslmode'], 'require')
        self.assertEqual(config['OPTIONS']['options'], '-c search_path=spacegames')
        self.assertIsNone(config['OPTIONS']['prepare_threshold'])
        self.assertTrue(config['DISABLE_SERVER_SIDE_CURSORS'])

    def test_existing_postgres_connection_keeps_its_default_schema(self):
        config = database_config(Path('.'), {'DATABASE_URL': 'postgresql://user:pass@host/db'})
        self.assertNotIn('options', config['OPTIONS'])

    def test_schema_rejects_injection_and_reserved_names(self):
        for schema in ['spacegames;DROP SCHEMA public', 'public', 'auth', 'pg_temp']:
            with self.subTest(schema=schema), self.assertRaises(ImproperlyConfigured):
                database_config(Path('.'), {
                    'DATABASE_URL': 'postgresql://user:pass@host/db', 'DATABASE_SCHEMA': schema,
                })

    def test_database_url_rejects_non_postgres(self):
        with self.assertRaises(ImproperlyConfigured):
            database_config(Path('.'), {'DATABASE_URL': 'sqlite:///other.sqlite3'})
