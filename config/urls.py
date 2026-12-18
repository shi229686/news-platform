from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from media_library import views as media_library_views

urlpatterns = [
    # Must stay above admin.site.urls: the admin include answers 404 for
    # anything it does not know, so a later registration would never match.
    path('admin/media-library/', media_library_views.index, name='media_library'),
    path('admin/media-library/api/list/', media_library_views.api_list,
         name='media_library_list'),
    path('console/', include('console.urls')),
    path('admin/', admin.site.urls),
    path('api/', include('accounts.urls')),
    path('api/', include('news.urls')),
    path('api/', include('interaction.urls')),
    path('api/', include('announcement.urls')),
    path('api/', include('content_control.urls')),
    path('api/', include('analytics.urls')),
    path('api/', include('library.urls')),
    path('', include('news.frontend_urls')),
    path('', include('accounts.frontend_urls')),
    path('', include('interaction.frontend_urls')),
    path('', include('links.urls')),
    path('', include('library.frontend_urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
