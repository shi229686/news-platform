from django.urls import path
from . import views

urlpatterns = [
    path('comments/', views.CommentListAPIView.as_view(), name='api_comments'),
    path('comments/create/', views.CommentCreateAPIView.as_view(), name='api_comment_create'),
    path('comments/<int:pk>/delete/', views.CommentDeleteAPIView.as_view(), name='comment-delete'),
    path('comments/<int:pk>/toggle-pin/', views.CommentTogglePinAPIView.as_view(), name='comment-toggle-pin'),
    path('like/', views.LikeAPIView.as_view(), name='api_like'),
    path('like-comment/', views.LikeAPIView.as_view(), name='like_comment'),
    path('reports/create/', views.ReportCreateAPIView.as_view(), name='api_report_create'),
    path('view-log/', views.ViewLogCreateAPIView.as_view(), name='api_view_log'),
    path('review/comments/', views.ReviewCommentListAPIView.as_view(), name='review-comment-list'),
    path('review/comments/<int:pk>/action/', views.ReviewCommentActionAPIView.as_view(), name='review-comment-action'),
    path('notifications/unread-count/', views.UnreadNotificationCountAPIView.as_view(), name='unread-notification-count'),
]