from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAdminUser
from django.utils import timezone


class DashboardStatsAPIView(APIView):
    permission_classes = [IsAdminUser]

    def get(self, request):
        from accounts.models import User
        from news.models import News, ViewLog
        from interaction.models import Comment

        today = timezone.localdate()
        data = {
            'user_count': User.objects.exclude(status='deleted').count(),
            'news_count': News.objects.count(),
            'comment_count': Comment.objects.count(),
            'pending_review': (
                News.objects.filter(status='pending').count()
                + Comment.objects.filter(status='pending').count()
            ),
            'today_views': ViewLog.objects.filter(viewed_date=today).count(),
        }
        return Response({'code': 200, 'data': data})
