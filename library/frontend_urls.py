from django.urls import path

from . import views

urlpatterns = [
    path('books/', views.books_view, name='books-page'),
    path('books/manage/', views.books_manage_view, name='books-manage-page'),
    path('books/series/<int:pk>/', views.book_series_view, name='book-series-page'),
    path('books/series/<int:pk>/download/', views.book_series_download_view, name='book-series-download'),
    path('books/<int:pk>/', views.book_detail_view, name='book-detail-page'),
    path('books/<int:pk>/download/', views.book_download_view, name='book-download'),
]
