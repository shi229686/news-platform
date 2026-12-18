from django.urls import path
from . import views

urlpatterns = [
    path('announcements/active/', views.ActiveAnnouncementAPIView.as_view(), name='announcement-active'),
]