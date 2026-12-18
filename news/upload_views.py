import io
import logging
import os
import uuid

from django.conf import settings
from django.core.files.storage import default_storage
from PIL import Image, UnidentifiedImageError
from rest_framework import permissions
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from config import cos_storage
from config.permissions import IsActiveUser

logger = logging.getLogger(__name__)

MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 40 * 1000 * 1000  # decompression bomb guard

FORMAT_EXT = {'JPEG': '.jpg', 'PNG': '.png', 'GIF': '.gif', 'WEBP': '.webp'}
ALLOWED_CONTENT_TYPES = {'image/jpeg', 'image/png', 'image/gif', 'image/webp'}


class ImageUploadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsActiveUser]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        upload = request.FILES.get('image')
        if not upload:
            return Response({'success': False, 'message': '请选择图片'}, status=400)

        if upload.content_type not in ALLOWED_CONTENT_TYPES:
            return Response({'success': False, 'message': '不支持的图片格式'}, status=400)

        if upload.size > MAX_BYTES:
            return Response({'success': False, 'message': '图片大小不能超过10MB'}, status=400)

        data = upload.read()
        try:
            probe = Image.open(io.BytesIO(data))
            probe.verify()
            # verify() leaves the file unusable, reopen for real metadata.
            probe = Image.open(io.BytesIO(data))
            width, height = probe.size
            image_format = (probe.format or '').upper()
        except (UnidentifiedImageError, OSError, ValueError):
            return Response({'success': False, 'message': '图片文件无效或已损坏'}, status=400)

        if image_format not in FORMAT_EXT:
            return Response({'success': False, 'message': '图片真实格式不受支持'}, status=400)
        if width * height > MAX_PIXELS:
            return Response({'success': False, 'message': '图片分辨率过大'}, status=400)

        # Never trust the client supplied extension: derive it from the bytes.
        ext = FORMAT_EXT[image_format]
        key = 'uploads/%s%s' % (uuid.uuid4().hex, ext)

        # Object storage first: the CDN sits in front of the bucket, so this one
        # write is all it takes for the image to be served from the edge.
        url = None
        if cos_storage.upload_enabled():
            try:
                url = cos_storage.put_bytes(key, data, upload.content_type)
            except Exception:  # network down, credentials rotated, quota...
                # Never lose an upload because COS is unhappy: keep the editor
                # working on local media and log loudly for the operator.
                logger.exception('COS 上传失败，回退到本地 media 存储：%s', key)

        if url is None:
            saved = default_storage.save(key, io.BytesIO(data))
            url = settings.MEDIA_URL + saved

        return Response({
            'success': True,
            'url': url,
            'filename': os.path.basename(upload.name),
            'width': width,
            'height': height,
        })
