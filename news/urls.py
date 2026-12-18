from django.urls import path

from . import upload_views, views

urlpatterns = [
    path('news/', views.NewsListAPIView.as_view(), name='news-list'),
    path('news/<int:pk>/', views.NewsDetailAPIView.as_view(), name='news-detail'),
    path('news/<int:pk>/like/', views.NewsLikeAPIView.as_view(), name='news-like'),
    path('news/<int:pk>/edit/', views.NewsEditAPIView.as_view(), name='news-edit'),
    path('submit/', views.NewsSubmitAPIView.as_view(), name='news-submit'),
    path('tags/', views.TagListAPIView.as_view(), name='tag-list'),
    path('categories/', views.CategoryListAPIView.as_view(), name='category-list'),
    path('collections/', views.CollectionListAPIView.as_view(), name='collection-list'),
    path('review/news/', views.ReviewNewsListAPIView.as_view(), name='review-news-list'),
    path('review/news/<int:pk>/action/', views.ReviewNewsActionAPIView.as_view(), name='review-news-action'),
    path('upload/image/', upload_views.ImageUploadAPIView.as_view(), name='image-upload'),
]
