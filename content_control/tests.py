import json

from django.test import TestCase

from accounts.models import User
from content_control.models import SensitiveWord
from content_control.sanitizer import sanitize_html
from content_control.services import invalidate_sensitive_words
from content_control.utils import DFAFilter


class SanitizerTests(TestCase):
    def test_script_is_removed(self):
        self.assertNotIn('<script', sanitize_html('<p>ok</p><script>alert(1)</script>'))

    def test_javascript_href_is_removed(self):
        out = sanitize_html('<a href="javascript:alert(1)">x</a>')
        self.assertNotIn('javascript:', out)

    def test_allowed_embed_kept(self):
        out = sanitize_html(
            '<iframe src="https://player.bilibili.com/player.html?bvid=BV1"></iframe>')
        self.assertIn('<iframe', out)

    def test_foreign_embed_removed(self):
        out = sanitize_html('<iframe src="https://evil.example.com/x"></iframe>')
        self.assertNotIn('<iframe', out)

    def test_video_is_allowed(self):
        out = sanitize_html('<video src="/media/a.mp4" controls></video>')
        self.assertIn('<video', out)

    def test_dangerous_css_is_dropped(self):
        out = sanitize_html('<div style="width:1px;position:fixed;top:0">x</div>')
        self.assertNotIn('expression', out)


class DFAFilterTests(TestCase):
    def test_filter_preserves_original_case(self):
        dfa = DFAFilter()
        dfa.add_word('bad')
        self.assertEqual(dfa.filter('A Bad Word'), 'A *** Word')

    def test_check_is_case_insensitive(self):
        dfa = DFAFilter()
        dfa.add_word('Bad')
        self.assertEqual(dfa.check('xx BAD yy'), ['bad'])


class SensitiveMiddlewareTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('writer', 'w@example.com', 'Str0ngPass!23')
        self.client.force_login(self.user)
        SensitiveWord.objects.create(word='违规词')
        invalidate_sensitive_words()

    def test_json_body_is_checked(self):
        resp = self.client.post('/api/comments/create/',
                                json.dumps({'content': '这里包含违规词'}),
                                content_type='application/json')
        self.assertEqual(resp.status_code, 400)
        self.assertIn('敏感词', resp.json()['message'])

    def test_clean_json_body_passes(self):
        resp = self.client.post('/api/comments/create/',
                                json.dumps({'content': '这是一条正常评论'}),
                                content_type='application/json')
        self.assertEqual(resp.status_code, 200)
