from django.urls import path

from . import views

urlpatterns = [
    path('', views.index_view, name='index'),
    path('news/<int:news_id>/', views.news_detail_view, name='news-detail-page'),
    path('category/<int:category_id>/', views.category_view, name='category-page'),
    path('collection/<int:collection_id>/', views.collection_view, name='collection-page'),
    path('tag/<int:tag_id>/', views.tag_view, name='tag-page'),
    path('submit/', views.submit_view, name='submit-page'),
    path('user/posts/<int:news_id>/edit/', views.edit_submit_view, name='news-edit-page'),
    path('review/', views.review_view, name='review-page'),
    path('all-news/', views.all_news_view, name='all-news-page'),
]
