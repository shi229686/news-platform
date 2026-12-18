import json

from django.test import TestCase

from .models import EmailVerificationCode, User


class RegistrationTests(TestCase):
    def test_api_register_requires_email_code(self):
        resp = self.client.post(
            '/api/register/',
            json.dumps({'username': 'newbie', 'email': 'n@example.com',
                        'password': 'Str0ngPass!23'}),
            content_type='application/json')
        self.assertEqual(resp.status_code, 400)
        self.assertFalse(User.objects.filter(username='newbie').exists())

    def test_api_register_with_valid_code(self):
        EmailVerificationCode.create_for_email('ok@example.com')
        code = EmailVerificationCode.objects.get(email='ok@example.com').code
        resp = self.client.post(
            '/api/register/',
            json.dumps({'username': 'newbie', 'email': 'ok@example.com',
                        'password': 'Str0ngPass!23', 'code': code}),
            content_type='application/json')
        self.assertEqual(resp.status_code, 201)
        self.assertTrue(User.objects.filter(username='newbie').exists())

    def test_code_is_single_use(self):
        rec = EmailVerificationCode.create_for_email('once@example.com')
        ok, _ = EmailVerificationCode.consume('once@example.com', rec.code)
        self.assertTrue(ok)
        ok2, _ = EmailVerificationCode.consume('once@example.com', rec.code)
        self.assertFalse(ok2)

    def test_wrong_code_increments_attempts(self):
        rec = EmailVerificationCode.create_for_email('bad@example.com')
        ok, _ = EmailVerificationCode.consume('bad@example.com', '000000')
        self.assertFalse(ok)
        rec.refresh_from_db()
        self.assertEqual(rec.attempts, 1)

    def test_email_must_be_unique(self):
        User.objects.create_user('u1', 'dup@example.com', 'Str0ngPass!23')
        resp = self.client.post(
            '/api/register/',
            json.dumps({'username': 'u2', 'email': 'dup@example.com',
                        'password': 'Str0ngPass!23', 'code': '123456'}),
            content_type='application/json')
        self.assertEqual(resp.status_code, 400)


class LoginTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('loginuser', 'l@example.com', 'Str0ngPass!23')

    def test_open_redirect_is_blocked(self):
        resp = self.client.post(
            '/login/?next=https://evil.example.com',
            {'username': 'loginuser', 'password': 'Str0ngPass!23'})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp['Location'], '/')

    def test_relative_next_is_kept(self):
        resp = self.client.post(
            '/login/?next=/user/posts/',
            {'username': 'loginuser', 'password': 'Str0ngPass!23'})
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp['Location'], '/user/posts/')

    def test_banned_user_cannot_login(self):
        self.user.status = 'banned'
        self.user.save()
        resp = self.client.post('/login/', {'username': 'loginuser', 'password': 'Str0ngPass!23'})
        self.assertEqual(resp.status_code, 200)


class EmailPrivacyTests(TestCase):
    def test_reset_code_does_not_disclose_accounts(self):
        resp = self.client.post(
            '/api/send-reset-code/',
            json.dumps({'email': 'nobody@example.com'}),
            content_type='application/json')
        self.assertEqual(resp.status_code, 200)


class AllowedHostsTests(TestCase):
    def test_www_variant_is_added(self):
        from config.settings import _expand_allowed_hosts
        self.assertIn('www.example.com', _expand_allowed_hosts(['example.com']))

    def test_ip_and_localhost_are_untouched(self):
        from config.settings import _expand_allowed_hosts
        self.assertEqual(_expand_allowed_hosts(['1.2.3.4']), ['1.2.3.4'])
        self.assertEqual(_expand_allowed_hosts(['localhost']), ['localhost'])

    def test_no_double_www_prefix(self):
        from config.settings import _expand_allowed_hosts
        hosts = _expand_allowed_hosts(['www.example.com'])
        self.assertEqual(hosts.count('www.example.com'), 1)
        self.assertNotIn('www.www.example.com', hosts)
