from rest_framework import serializers

from .models import Comment, Report


class CommentSerializer(serializers.ModelSerializer):
    user = serializers.SerializerMethodField()
    replies = serializers.SerializerMethodField()
    liked = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ('id', 'content', 'user', 'like_count', 'is_pinned',
                  'liked', 'created_at', 'replies')

    def get_user(self, obj):
        return {'id': obj.user_id, 'username': obj.user.username}

    def get_liked(self, obj):
        liked_ids = self.context.get('liked_ids')
        if liked_ids is not None:
            return obj.pk in liked_ids
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            from .models import CommentLike
            return CommentLike.objects.filter(user=request.user, comment=obj).exists()
        return False

    def get_replies(self, obj):
        # Reads the prefetch cache (replies__user) instead of issuing one
        # query per comment.
        replies = [r for r in obj.replies.all()
                   if r.status == Comment.StatusChoices.APPROVED]
        return [{
            'id': r.pk,
            'content': r.content,
            'user': {'id': r.user_id, 'username': r.user.username},
            'created_at': r.created_at,
        } for r in replies]


class ReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Report
        fields = ('target_type', 'target_id', 'reason')

    def validate_target_type(self, value):
        if value not in ('news', 'comment'):
            raise serializers.ValidationError('无效的举报类型')
        return value

    def validate_reason(self, value):
        value = (value or '').strip()
        if len(value) < 2:
            raise serializers.ValidationError('请填写举报理由')
        if len(value) > 500:
            raise serializers.ValidationError('举报理由过长')
        return value

    def validate(self, data):
        from news.models import News
        target_type = data['target_type']
        target_id = data['target_id']
        if target_type == 'news':
            exists = News.objects.filter(pk=target_id).exists()
        else:
            exists = Comment.objects.filter(pk=target_id).exists()
        if not exists:
            raise serializers.ValidationError('举报目标不存在')
        return data


class ReviewCommentSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    news_title = serializers.CharField(source='news.title', read_only=True)

    class Meta:
        model = Comment
        fields = ('id', 'content', 'user_name', 'news_title', 'news_id', 'created_at')
