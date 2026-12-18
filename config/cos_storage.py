"""Single place where this site talks to Tencent COS.

Credentials never reach the browser: the bucket is read by the Django process
only, and the browser gets plain CDN URLs.

Configuration resolution order:

1. environment variables (``COS_REGION``, ``COS_BUCKET``, ``COS_SECRET_ID``,
   ``COS_SECRET_KEY``, ``CDN_DOMAIN``)
2. ``BASE_DIR/.env.cos`` — ``KEY=VALUE`` lines, root-only, git-ignored

A missing configuration must never take the site down: :func:`enabled` returns
False and callers fall back to the local media storage.
"""
from __future__ import annotations

import threading
from pathlib import Path
from urllib.parse import quote

from django.conf import settings

_LOCK = threading.Lock()
_STATE: dict = {
    "loaded": False,
    "client": None,
    "bucket": "",
    "region": "",
    "cdn": "",
    "error": "",
}

ENV_FILE = ".env.cos"
DEFAULT_REGION = "ap-shanghai"
DEFAULT_CDN = ""
THUMB_PARAM = "?imageMogr2/thumbnail/%dx"


def _read_env_file() -> dict:
    path = Path(settings.BASE_DIR) / ENV_FILE
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}
    values = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def _load() -> dict:
    with _LOCK:
        if _STATE["loaded"]:
            return _STATE
        from_file = _read_env_file()

        def value(name: str, default: str = "") -> str:
            return os_env(name) or from_file.get(name, "") or default

        region = value("COS_REGION", DEFAULT_REGION)
        bucket = value("COS_BUCKET")
        secret_id = value("COS_SECRET_ID")
        secret_key = value("COS_SECRET_KEY")
        cdn = value("CDN_DOMAIN", DEFAULT_CDN).rstrip("/")

        client = None
        error = ""
        if bucket and secret_id and secret_key:
            try:
                from qcloud_cos import CosConfig, CosS3Client

                client = CosS3Client(
                    CosConfig(
                        Region=region,
                        SecretId=secret_id,
                        SecretKey=secret_key,
                        Scheme="https",
                        Timeout=15,
                    )
                )
            except Exception as exc:  # pragma: no cover - import/config failure
                error = "COS 客户端初始化失败: %s" % exc
        else:
            error = "COS 未配置（缺少 COS_BUCKET / COS_SECRET_ID / COS_SECRET_KEY）"

        _STATE.update(
            loaded=True,
            client=client,
            bucket=bucket,
            region=region,
            cdn=cdn,
            error=error,
        )
        return _STATE


def os_env(name: str) -> str:
    import os

    return os.environ.get(name, "")


def enabled() -> bool:
    return _load()["client"] is not None


def error() -> str:
    return "" if enabled() else _load()["error"]


def object_url(key: str) -> str:
    """Public CDN URL for an object key (Chinese prefixes percent-encoded)."""
    state = _load()
    return "%s/%s" % (state["cdn"], quote(key, safe="/"))


def thumb_url(key: str, width: int = 240) -> str:
    """CDN URL that asks the image pipeline for a small copy."""
    return object_url(key) + THUMB_PARAM % width


def list_dir(prefix: str = "", marker: str = "", max_keys: int = 1000) -> dict:
    """List one directory level: sub-prefixes plus the files directly inside."""
    state = _load()
    client = state["client"]
    if client is None:
        raise RuntimeError(state["error"])

    response = client.list_objects(
        Bucket=state["bucket"],
        Prefix=prefix,
        Delimiter="/",
        Marker=marker or "",
        MaxKeys=max_keys,
    )

    dirs = [item["Prefix"] for item in response.get("CommonPrefixes", []) or []]
    files = []
    for item in response.get("Contents", []) or []:
        key = item.get("Key", "")
        if not key or key.endswith("/"):
            continue
        files.append(
            {
                "key": key,
                "name": key.rsplit("/", 1)[-1],
                "size": int(item.get("Size") or 0),
                "mtime": item.get("LastModified", ""),
                "url": object_url(key),
                "thumb": thumb_url(key),
            }
        )

    return {
        "prefix": prefix,
        "dirs": dirs,
        "files": files,
        "truncated": str(response.get("IsTruncated", "false")).lower() == "true",
        "next": response.get("NextMarker", "") or "",
        "cdn": state["cdn"],
    }


def put_bytes(key: str, data: bytes, content_type: str) -> str:
    """Upload one object and return its CDN URL (used by the upload endpoint)."""
    state = _load()
    client = state["client"]
    if client is None:
        raise RuntimeError(state["error"])
    client.put_object(
        Bucket=state["bucket"],
        Key=key,
        Body=data,
        ContentType=content_type,
        CacheControl="public, max-age=31536000, immutable",
    )
    return object_url(key)


def upload_enabled() -> bool:
    """True when new uploads should go to COS instead of local media.

    Set ``COS_UPLOAD_ENABLED=0`` (environment or ``.env.cos``) to roll the
    upload path back to local storage without touching the code.
    """
    flag = os_env("COS_UPLOAD_ENABLED") or _read_env_file().get("COS_UPLOAD_ENABLED", "1")
    return enabled() and str(flag).strip().lower() not in ("0", "false", "no", "off")


def head_size(key: str):
    """Size of one object in bytes, or None when it does not exist."""
    state = _load()
    client = state["client"]
    if client is None:
        raise RuntimeError(state["error"])
    try:
        head = client.head_object(Bucket=state["bucket"], Key=key)
    except Exception:
        return None
    try:
        return int(head.get("Content-Length") or head.get("content-length") or 0)
    except (TypeError, ValueError):
        return None
