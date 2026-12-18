from django.urls import path
from . import views

urlpatterns = [
    path('register/', views.register_api, name='api_register'),
    path('login/', views.login_api, name='api_login'),
    path('send-verification-code/', views.send_verification_code_api, name='api_send_code'),
    path('send-reset-code/', views.send_reset_code_api, name='api_send_reset_code'),
    path('reset-password/', views.reset_password_api, name='api_reset_password'),
    path('send-change-email-code/', views.send_change_email_code_api, name='api_send_change_email_code'),
    path('user/profile/', views.user_profile_api, name='api_user_profile'),
    path('user/change-password/', views.change_password_api, name='api_change_password'),
]