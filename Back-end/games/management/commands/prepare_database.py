from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection


class Command(BaseCommand):
    help = 'Prepara o schema privado do PostgreSQL antes das migrações.'

    def handle(self, *args, **options):
        schema = settings.DATABASE_SCHEMA
        if not schema:
            self.stdout.write('Schema padrão preservado.')
            return
        if connection.vendor != 'postgresql':
            raise CommandError('O schema privado requer PostgreSQL.')
        quoted = connection.ops.quote_name(schema)
        with connection.cursor() as cursor:
            cursor.execute(f'CREATE SCHEMA IF NOT EXISTS {quoted}')
            cursor.execute(f'REVOKE ALL ON SCHEMA {quoted} FROM PUBLIC')
            cursor.execute("SELECT rolname FROM pg_roles WHERE rolname IN ('anon', 'authenticated')")
            for (role,) in cursor.fetchall():
                cursor.execute(f'REVOKE ALL ON SCHEMA {quoted} FROM {connection.ops.quote_name(role)}')
        self.stdout.write(self.style.SUCCESS('Schema privado preparado.'))
