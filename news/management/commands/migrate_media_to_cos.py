"""Move the images that still live on local disk into COS.

The site stores image references as plain strings, so "migrating" is two
independent jobs:

1. copy every file in ``media/uploads/`` to the bucket under the same name
2. rewrite the strings that pointed at ``/media/uploads/...``

Run ``--dry-run`` first: it uploads nothing and prints exactly what would
change. Every uploaded file is verified by comparing Content-Length with the
local size before any database row is touched.
"""
from __future__ import annotations

import mimetypes
import re
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from config import cos_storage
from news.models import News

# ``/media/uploads/x.jpg``, ``http://host/media/uploads/x.jpg`` and
# ``https://host/media/uploads/x.jpg`` all collapse to the CDN equivalent.
# Anything else that merely contains the word "media" (media.people.com.cn)
# is deliberately left alone: only the ``/media/uploads/`` path is ours.
MEDIA_REF = re.compile(r"(?:https?://[^/\"'\s>]+)?/media/uploads/")


class Command(BaseCommand):
    help = "把 media/uploads 里的图片上传到 COS，并把正文里的 /media/uploads 引用改成 CDN 地址"

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="只统计，不上传也不改库")
        parser.add_argument("--skip-upload", action="store_true", help="文件已经传过，只改数据库")

    def handle(self, *args, **options):
        dry = options["dry_run"]
        skip_upload = options["skip_upload"]

        if not cos_storage.enabled():
            raise CommandError("COS 未配置：%s" % cos_storage.error())

        source = Path(settings.MEDIA_ROOT) / "uploads"
        files = sorted(p for p in source.glob("*") if p.is_file()) if source.is_dir() else []
        self.stdout.write("本地待迁移文件：%d 个，共 %.1f MB" % (
            len(files), sum(p.stat().st_size for p in files) / 1024 / 1024))

        # ---- 1. upload -------------------------------------------------
        uploaded = skipped = 0
        failures = []
        if not skip_upload:
            for path in files:
                key = "uploads/%s" % path.name
                size = path.stat().st_size
                existing = cos_storage.head_size(key)
                if existing == size:
                    skipped += 1
                    continue
                if dry:
                    uploaded += 1
                    continue
                guessed = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
                try:
                    cos_storage.put_bytes(key, path.read_bytes(), guessed)
                except Exception as exc:  # keep going, report at the end
                    failures.append("%s: %s" % (path.name, exc))
                    continue
                if cos_storage.head_size(key) != size:
                    failures.append("%s: 上传后大小不一致" % path.name)
                    continue
                uploaded += 1
                if uploaded % 20 == 0:
                    self.stdout.write("  已上传 %d/%d" % (uploaded, len(files)))

        self.stdout.write("上传：%d 个，已存在跳过：%d 个，失败：%d 个" % (
            uploaded, skipped, len(failures)))
        for line in failures[:20]:
            self.stdout.write("  ! %s" % line)
        if failures:
            raise CommandError("有文件上传失败，数据库未改动")

        # ---- 2. rewrite ------------------------------------------------
        new_prefix = cos_storage.object_url("uploads/")
        pending = []
        hits = 0
        for news in News.objects.all().only("id", "content"):
            content = news.content or ""
            matches = MEDIA_REF.findall(content)
            if not matches:
                continue
            hits += len(matches)
            pending.append((news.id, MEDIA_REF.sub(new_prefix, content)))

        self.stdout.write("数据库引用：%d 处，涉及 %d 篇文章" % (hits, len(pending)))
        if dry:
            self.stdout.write(self.style.WARNING("dry-run：未上传、未改库。"))
            return

        with transaction.atomic():
            for news_id, content in pending:
                # .update() on purpose: save() would re-run the sanitiser on
                # already-clean HTML and could mangle the inline styles.
                News.objects.filter(pk=news_id).update(content=content)

        self.stdout.write(self.style.SUCCESS(
            "完成：%d 个文件在桶里，%d 篇文章的 %d 处引用已指向 %s" % (
                len(files), len(pending), hits, new_prefix)))
        self.stdout.write("本地 media/ 未删除，Nginx 的 /media/ 也还开着，可随时回滚。")
