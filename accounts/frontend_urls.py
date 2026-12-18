from django.urls import path

from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('forgot-password/', views.forgot_password_view, name='forgot_password'),
    path('logout/', views.logout_view, name='logout'),
    path('user/profile/', views.profile_view, name='user_profile'),
    path('user/posts/', views.my_posts_view, name='user_posts'),
    path('user/comments/', views.my_comments_view, name='user_comments'),
    path('user/reports/', views.my_reports_view, name='user_reports'),
    path('user/history/', views.history_view, name='user_history'),
    path('user/notifications/', views.notifications_view, name='user_notifications'),
]
