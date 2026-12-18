"""Admin-only, read-only browser for the COS bucket.

The page lists what is actually in the bucket (including files that were
uploaded straight from the console) and hands out CDN links.  Nothing here
writes, renames or deletes: the only side effect is a 60 second list cache.
"""
from django.contrib import admin
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import render

from config import cos_storage

CACHE_SECONDS = 60


def _index(request):
    state = cos_storage._load()
    return render(
        request,
        "admin/media_library.html",
        {
            "title": "素材库",
            "has_cos": cos_storage.enabled(),
            "cos_error": cos_storage.error(),
            "cdn": state["cdn"],
        },
    )


def _api_list(request):
    if not cos_storage.enabled():
        return JsonResponse({"ok": False, "error": cos_storage.error()}, status=503)

    prefix = (request.GET.get("prefix") or "").strip()
    marker = (request.GET.get("marker") or "").strip()
    cache_key = "cos:list:%s:%s" % (prefix, marker)

    payload = cache.get(cache_key)
    if payload is None:
        try:
            payload = cos_storage.list_dir(prefix, marker)
        except Exception as exc:  # network / credentials / bucket gone
            return JsonResponse(
                {"ok": False, "error": "读取 COS 失败：%s" % exc}, status=502
            )
        cache.set(cache_key, payload, CACHE_SECONDS)

    return JsonResponse({"ok": True, **payload})


index = admin.site.admin_view(_index)
api_list = admin.site.admin_view(_api_list)
