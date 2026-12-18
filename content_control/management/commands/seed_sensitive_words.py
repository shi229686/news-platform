from django.core.management.base import BaseCommand

from content_control.models import SensitiveWord
from content_control.services import invalidate_sensitive_words

# Minimal starter list. Extend it from the admin dashboard.
DEFAULT_WORDS = [
    '赌博', '博彩', '私彩', '代开发票', '办证',
    '枪支', '毒品', '冰毒', '摇头丸',
]


class Command(BaseCommand):
    help = '初始化一批基础敏感词（可按需扩充）'

    def add_arguments(self, parser):
        parser.add_argument('--words', nargs='*', default=None)

    def handle(self, *args, **options):
        words = options['words'] or DEFAULT_WORDS
        created = 0
        for word in words:
            _, was_created = SensitiveWord.objects.get_or_create(word=word)
            created += int(was_created)
        invalidate_sensitive_words()
        self.stdout.write(self.style.SUCCESS(
            'sensitive words: %s created, %s total' % (created, SensitiveWord.objects.count())))
