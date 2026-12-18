from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from news.models import ViewLog


class Command(BaseCommand):
    help = '删除过期的浏览日志（默认保留 90 天），避免 news_view_logs 无限增长'

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=90)

    def handle(self, *args, **options):
        cutoff = timezone.localdate() - timedelta(days=options['days'])
        deleted, _ = ViewLog.objects.filter(viewed_date__lt=cutoff).delete()
        self.stdout.write(self.style.SUCCESS(
            'deleted %s view log rows older than %s' % (deleted, cutoff)))
