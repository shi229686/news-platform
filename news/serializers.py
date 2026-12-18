import re

from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import serializers

from content_control.sanitizer import sanitize_html, strip_html

from .constants import ERA_MAP
from .models import (Category, Collection, News, NewsCategory,
                     NewsCollection, NewsTag, Tag)

User = get_user_model()


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ['id', 'name', 'created_at']


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'parent', 'sort_order', 'created_at']


class CollectionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Collection
        fields = ['id', 'name', 'description', 'parent', 'sort_order', 'created_at']


class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username']


class NewsListSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    category_names = serializers.SerializerMethodField()
    tag_names = serializers.SerializerMethodField()
    summary = serializers.SerializerMethodField()

    class Meta:
        model = News
        fields = [
            'id', 'title', 'summary', 'cover_image', 'cover_images',
            'video_url', 'category_names', 'tag_names', 'author',
            'view_count', 'like_count', 'is_pinned', 'is_hot',
            'status', 'event_period', 'event_year', 'created_at',
        ]

    # These three read from the prefetched relation cache instead of issuing
    # one query per row. Views must add .prefetch_related('categories', 'tags').
    def get_category_names(self, obj):
        return [c.name for c in obj.categories.all()]

    def get_tag_names(self, obj):
        return [t.name for t in obj.tags.all()]

    def get_summary(self, obj):
        text = strip_html(obj.content)
        return text[:200] + '...' if len(text) > 200 else text


class ReviewNewsSerializer(NewsListSerializer):
    content = serializers.SerializerMethodField()

    class Meta(NewsListSerializer.Meta):
        fields = NewsListSerializer.Meta.fields + [
            'content', 'cover_image', 'cover_images', 'video_url',
        ]

    def get_content(self, obj):
        # The moderation screen renders this straight into the DOM, so it is
        # sanitised here as well - including rows stored before sanitising.
        return sanitize_html(obj.content)


class NewsDetailSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    categories = CategorySerializer(many=True, read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    collections = CollectionSerializer(many=True, read_only=True)
    category_ids = serializers.SerializerMethodField()
    tag_ids = serializers.SerializerMethodField()
    collection_ids = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    content = serializers.SerializerMethodField()

    class Meta:
        model = News
        fields = [
            'id', 'title', 'content', 'cover_image', 'cover_images',
            'video_url', 'author', 'categories', 'tags', 'collections',
            'category_ids', 'tag_ids', 'collection_ids',
            'view_count', 'like_count', 'is_liked',
            'status', 'reject_reason', 'event_period', 'event_year',
            'created_at', 'updated_at',
        ]

    def get_content(self, obj):
        return sanitize_html(obj.content)

    def get_category_ids(self, obj):
        return [c.id for c in obj.categories.all()]

    def get_tag_ids(self, obj):
        return [t.id for t in obj.tags.all()]

    def get_collection_ids(self, obj):
        return [c.id for c in obj.collections.all()]

    def get_is_liked(self, obj):
        liked_ids = self.context.get('liked_ids')
        if liked_ids is not None:
            return obj.pk in liked_ids
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            return obj.like_set.filter(user=request.user).exists()
        return False


class NewsSubmitSerializer(serializers.ModelSerializer):
    category_ids = serializers.ListField(
        child=serializers.IntegerField(), write_only=True, required=False, default=list)
    tag_ids = serializers.ListField(
        child=serializers.IntegerField(), write_only=True, required=False, default=list)
    collection_ids = serializers.ListField(
        child=serializers.IntegerField(), write_only=True, required=False, default=list)

    class Meta:
        model = News
        fields = [
            'title', 'content', 'cover_image', 'cover_images',
            'video_url', 'scheduled_at', 'event_period', 'event_year',
            'category_ids', 'tag_ids', 'collection_ids',
        ]

    def validate_title(self, value):
        value = (value or '').strip()
        if len(value) < 2:
            raise serializers.ValidationError('标题至少2个字符')
        return value

    def validate_content(self, value):
        # Store sanitised markup: the moderation UI and the public page both
        # render it, so unsafe input must never reach the database.
        cleaned = sanitize_html(value)
        text = strip_html(cleaned)
        if len(text) < 5:
            raise serializers.ValidationError('内容至少5个字符')
        return cleaned

    def validate(self, attrs):
        period = attrs.get('event_period') or ''
        year = attrs.get('event_year')
        if period:
            if period not in ERA_MAP:
                raise serializers.ValidationError(
                    {'event_period': u'事件年代不合法'})
            lo, hi, _ = ERA_MAP[period]
            if year is not None and not (lo <= year <= hi):
                raise serializers.ValidationError(
                    {'event_year': u'年份需在 %d—%d 之间' % (lo, hi)})
        elif year is not None:
            raise serializers.ValidationError(
                {'event_period': u'填写年份时必须选择事件年代'})
        return attrs

    @staticmethod
    def _check_ids(values, model, label):
        values = list(dict.fromkeys(values or []))
        if not values:
            return []
        existing = set(model.objects.filter(id__in=values).values_list('id', flat=True))
        missing = [v for v in values if v not in existing]
        if missing:
            raise serializers.ValidationError(f'{label}不存在: {missing}')
        return values

    def validate_category_ids(self, value):
        return self._check_ids(value, Category, '分类')

    def validate_tag_ids(self, value):
        return self._check_ids(value, Tag, '标签')

    def validate_collection_ids(self, value):
        return self._check_ids(value, Collection, '合集')

    def _save_relations(self, news, category_ids, tag_ids, collection_ids):
        NewsCategory.objects.filter(news=news).delete()
        NewsTag.objects.filter(news=news).delete()
        NewsCollection.objects.filter(news=news).delete()
        NewsCategory.objects.bulk_create(
            [NewsCategory(news=news, category_id=i) for i in category_ids], ignore_conflicts=True)
        NewsTag.objects.bulk_create(
            [NewsTag(news=news, tag_id=i) for i in tag_ids], ignore_conflicts=True)
        NewsCollection.objects.bulk_create(
            [NewsCollection(news=news, collection_id=i) for i in collection_ids],
            ignore_conflicts=True)

    def create(self, validated_data):
        category_ids = validated_data.pop('category_ids', [])
        tag_ids = validated_data.pop('tag_ids', [])
        collection_ids = validated_data.pop('collection_ids', [])
        with transaction.atomic():
            news = News.objects.create(**validated_data)
            self._save_relations(news, category_ids, tag_ids, collection_ids)
        return news

    def update(self, instance, validated_data):
        category_ids = validated_data.pop('category_ids', None)
        tag_ids = validated_data.pop('tag_ids', None)
        collection_ids = validated_data.pop('collection_ids', None)
        with transaction.atomic():
            for field, value in validated_data.items():
                setattr(instance, field, value)
            instance.save()
            if category_ids is not None:
                NewsCategory.objects.filter(news=instance).delete()
                NewsCategory.objects.bulk_create(
                    [NewsCategory(news=instance, category_id=i) for i in category_ids],
                    ignore_conflicts=True)
            if tag_ids is not None:
                NewsTag.objects.filter(news=instance).delete()
                NewsTag.objects.bulk_create(
                    [NewsTag(news=instance, tag_id=i) for i in tag_ids],
                    ignore_conflicts=True)
            if collection_ids is not None:
                NewsCollection.objects.filter(news=instance).delete()
                NewsCollection.objects.bulk_create(
                    [NewsCollection(news=instance, collection_id=i) for i in collection_ids],
                    ignore_conflicts=True)
        return instance
