import json

from django.contrib.auth import get_user_model
from django.test import TestCase

from interaction.models import Comment, Notification, Report
from library.models import Book
from news.models import News

User = get_user_model()


class ConsoleAccessTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            'cstaff', 'cstaff@example.com', 'Str0ngPass!23', is_staff=True)
        self.user = User.objects.create_user('cuser', 'cuser@example.com', 'Str0ngPass!23')
        self.news = News.objects.create(
            title='控制台测试', content='<p>正文内容够长</p>', author=self.user,
            status=News.StatusChoices.PENDING)

    def test_anonymous_redirects_to_login(self):
        r = self.client.get('/console/')
        self.assertEqual(r.status_code, 302)
        self.assertIn('/login/', r['Location'])

    def test_non_staff_gets_404(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get('/console/').status_code, 404)

    def test_staff_pages_render(self):
        self.client.force_login(self.staff)
        urls = ['/console/', '/console/inbox/', '/console/inbox/?tab=comments',
                '/console/inbox/?tab=reports', '/console/news/', '/console/news/new/',
                '/console/news/%d/edit/' % self.news.pk, '/console/books/',
                '/console/users/', '/console/taxonomy/', '/console/media/',
                '/console/settings/']
        for url in urls:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    def test_reader_shell_has_new_nav(self):
        html = self.client.get('/').content.decode()
        self.assertIn('site-nav', html)
        self.assertIn('mobile-tabbar', html)
        self.assertNotIn('id="sidebar"', html)

    def test_inbox_page_contains_pending_item_json(self):
        import re
        self.client.force_login(self.staff)
        html = self.client.get('/console/inbox/').content.decode()
        self.assertIn('inbox-data', html)
        m = re.search(r'<script id="inbox-data" type="application/json">(.*?)</script>', html, re.S)
        self.assertIsNotNone(m)
        data = json.loads(m.group(1))
        self.assertEqual(data[0]['title'], '控制台测试')


class ConsoleActionTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            'cstaff2', 'cstaff2@example.com', 'Str0ngPass!23', is_staff=True)
        self.user = User.objects.create_user('cuser2', 'cuser2@example.com', 'Str0ngPass!23')
        self.news = News.objects.create(
            title='待审测试', content='<p>正文内容够长</p>', author=self.user,
            status=News.StatusChoices.PENDING)

    def test_bulk_approve(self):
        self.client.force_login(self.staff)
        r = self.client.post('/console/api/news/bulk/',
                             json.dumps({'ids': [self.news.pk], 'action': 'approve'}),
                             content_type='application/json')
        self.assertEqual(r.status_code, 200)
        self.news.refresh_from_db()
        self.assertEqual(self.news.status, News.StatusChoices.APPROVED)

    def test_news_save_create(self):
        self.client.force_login(self.staff)
        r = self.client.post('/console/api/news/save/',
                             json.dumps({'title': '新建测试', 'content': '<p>这是一段正文内容</p>',
                                         'status': 'approved', 'is_pinned': True}),
                             content_type='application/json')
        self.assertEqual(r.status_code, 200)
        n = News.objects.get(title='新建测试')
        self.assertEqual(n.status, News.StatusChoices.APPROVED)
        self.assertEqual(n.author_id, self.staff.pk)
        self.assertTrue(n.is_pinned)

    def test_news_save_edit(self):
        self.client.force_login(self.staff)
        r = self.client.post('/console/api/news/save/',
                             json.dumps({'id': self.news.pk, 'title': '改过的标题',
                                         'content': '<p>改过的正文内容</p>',
                                         'status': 'approved'}),
                             content_type='application/json')
        self.assertEqual(r.status_code, 200)
        self.news.refresh_from_db()
        self.assertEqual(self.news.title, '改过的标题')
        self.assertEqual(self.news.status, News.StatusChoices.APPROVED)

    def test_inbox_approve_uses_review_api(self):
        self.client.force_login(self.staff)
        r = self.client.post('/api/review/news/%d/action/' % self.news.pk,
                             json.dumps({'action': 'approve'}),
                             content_type='application/json')
        self.assertEqual(r.status_code, 200)
        self.news.refresh_from_db()
        self.assertEqual(self.news.status, News.StatusChoices.APPROVED)

    def test_report_resolve(self):
        report = Report.objects.create(
            reporter=self.user, target_type='news', target_id=self.news.pk, reason='垃圾内容')
        self.client.force_login(self.staff)
        r = self.client.post('/console/api/reports/%d/' % report.pk,
                             json.dumps({'action': 'resolve', 'feedback': '已处理'}),
                             content_type='application/json')
        self.assertEqual(r.status_code, 200)
        report.refresh_from_db()
        self.assertEqual(report.status, Report.StatusChoices.RESOLVED)
        self.assertTrue(Notification.objects.filter(user=self.user).exists())

    def test_book_toggle(self):
        book = Book.objects.create(title='测试书', is_published=True)
        self.client.force_login(self.staff)
        r = self.client.post('/console/api/books/%d/toggle/' % book.pk)
        self.assertEqual(r.status_code, 200)
        book.refresh_from_db()
        self.assertFalse(book.is_published)
