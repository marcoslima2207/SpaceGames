import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'space_games.settings')
application = get_wsgi_application()

# Serve as capas incluídas no repositório também com DEBUG=False.
from django.conf import settings
from whitenoise import WhiteNoise

if not settings.DEBUG:
    application = WhiteNoise(application)
    application.add_files(str(settings.MEDIA_ROOT / 'jogos'), prefix='media/jogos/')
