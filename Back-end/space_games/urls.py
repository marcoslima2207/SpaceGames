from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView
)
from games.account_security import AccountTokenPairSerializer, AccountTokenRefreshSerializer

urlpatterns = [
    path('admin/', admin.site.urls),

    # App principal (frontend Django)
    path('', include('games.urls')),

    # API REST
    path('api/', include('games.api_urls')),

    # JWT Auth
    path('api/token/', TokenObtainPairView.as_view(serializer_class=AccountTokenPairSerializer), name='token_obtain_pair'),
    path('api/token/refresh/', TokenRefreshView.as_view(serializer_class=AccountTokenRefreshSerializer), name='token_refresh'),
]

# MEDIA (uploads)
if settings.DEBUG:
    urlpatterns += static(f'{settings.MEDIA_URL}jogos/', document_root=settings.MEDIA_ROOT / 'jogos')
