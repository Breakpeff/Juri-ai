from django.contrib import admin
from django.urls import path, include
from usuarios import views
from ia import views as ia_views
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('admin/', admin.site.urls),
    path('usuarios/', include('usuarios.urls')),
    path('login/', views.login, name='login'),
    path('clients/', views.clients, name='clientes'),
    path('clients/<int:client_id>/', views.client_detail, name='client_detail'),
    path('ia/', include('ia.urls')),
    path('martor/', include('martor.urls')),
]

# Adicione isso para as imagens funcionarem no ambiente de desenvolvimento
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)