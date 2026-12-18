import logging

from django.db import IntegrityError, transaction
from django.db.models import F

from .models import Comment, CommentLike, GuestCommentLike

logger = logging.getLogger('rmws')


def _like_target(user, guest_id):
    if user is not None and getattr(user, 'is_authenticated', False):
        return CommentLike, {'user': user}
    if guest_id:
        return GuestCommentLike, {'guest_id': guest_id}
    return None, None


def toggle_comment_like(user, comment, guest_id=''):
    """Toggle a comment like and keep the denormalised counter consistent."""
    model, lookup = _like_target(user, guest_id)
    if model is None:
        raise ValueError('missing like identity')

    with transaction.atomic():
        existing = model.objects.filter(comment=comment, **lookup).first()
        if existing:
            existing.delete()
            Comment.objects.filter(pk=comment.pk, like_count__gt=0).update(
                like_count=F('like_count') - 1)
            liked = False
        else:
            try:
                with transaction.atomic():
                    model.objects.create(comment=comment, **lookup)
                Comment.objects.filter(pk=comment.pk).update(
                    like_count=F('like_count') + 1)
                liked = True
            except IntegrityError:
                liked = True

    comment.refresh_from_db(fields=['like_count'])
    return liked, comment.like_count


def liked_comment_ids(user, comments, guest_id=''):
    model, lookup = _like_target(user, guest_id)
    if model is None:
        return set()
    ids = [c.pk for c in comments]
    if not ids:
        return set()
    return set(model.objects.filter(comment_id__in=ids, **lookup)
               .values_list('comment_id', flat=True))
