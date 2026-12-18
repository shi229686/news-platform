from django.urls import path
from . import views

urlpatterns = [
    path('admin/stats/', views.DashboardStatsAPIView.as_view(), name='admin-stats'),
]