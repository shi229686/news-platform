from django.urls import path

from . import views

app_name = 'console'

urlpatterns = [
    path('', views.overview, name='overview'),
    path('inbox/', views.inbox, name='inbox'),
    path('news/', views.news_list, name='news_list'),
    path('news/new/', views.news_edit, name='news_new'),
    path('news/<int:pk>/edit/', views.news_edit, name='news_edit'),
    path('books/', views.books, name='books'),
    path('users/', views.users, name='users'),
    path('taxonomy/', views.taxonomy, name='taxonomy'),
    path('media/', views.media, name='media'),
    path('settings/', views.settings_home, name='settings'),
    path('api/news/save/', views.api_news_save, name='api_news_save'),
    path('api/news/bulk/', views.api_news_bulk, name='api_news_bulk'),
    path('api/reports/<int:pk>/', views.api_report_action, name='api_report_action'),
    path('api/books/<int:pk>/toggle/', views.api_book_toggle, name='api_book_toggle'),
]
