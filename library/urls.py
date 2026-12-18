from django.urls import path

from . import views

urlpatterns = [
    path('books/', views.BookListAPIView.as_view(), name='book-list'),
    path('books/manage/', views.BookManageAPIView.as_view(), name='book-manage'),
    path('books/manage/<int:pk>/', views.BookManageAPIView.as_view(), name='book-manage-detail'),
    path('books/manage/<int:pk>/delete/', views.BookManageDeleteAPIView.as_view(), name='book-manage-delete'),
]
