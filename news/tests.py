import json

from django.test import TestCase

from accounts.models import User
from news.models import Category, Collection, News, NewsCategory, NewsTag, Tag


class NewsAPITests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('author', 'a@example.com', 'Str0ngPass!23')
        self.news = News.objects.create(
            title='测试标题一', content='<p>这是一段足够长的正文内容</p>',
            author=self.user, status=News.StatusChoices.APPROVED)
        self.category = Category.objects.create(name='分类A')
        self.tag = Tag.objects.create(name='标签A')
        self.collection = Collection.objects.create(name='合集A')
        NewsCategory.objects.create(news=self.news, category=self.category)
        NewsTag.objects.create(news=self.news, tag=self.tag)

    def test_filter_by_category_returns_200(self):
        resp = self.client.get('/api/news/?category_id=%s' % self.category.pk)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(len(resp.json()['results']), 1)

    def test_filter_by_tag_returns_200(self):
        resp = self.client.get('/api/news/?tag_id=%s' % self.tag.pk)
        self.assertEqual(resp.status_code, 200)

    def test_filter_by_collection_returns_200(self):
        resp = self.client.get('/api/news/?collection_id=%s' % self.collection.pk)
        self.assertEqual(resp.status_code, 200)

    def test_detail_sanitises_content(self):
        self.news.content = ('<p>safe</p><script>alert(1)</script>'
                             '<iframe src="https://evil.example.com/x"></iframe>')
        self.news.save()
        data = self.client.get('/api/news/%s/' % self.news.pk).json()['data']
        self.assertNotIn('<script', data['content'])
        self.assertNotIn('evil.example.com', data['content'])

    def test_view_is_counted_once_per_day(self):
        self.client.get('/news/%s/' % self.news.pk)
        self.news.refresh_from_db()
        first = self.news.view_count
        self.client.get('/news/%s/' % self.news.pk)
        self.news.refresh_from_db()
        self.assertEqual(self.news.view_count, first)

    def test_review_list_requires_staff(self):
        resp = self.client.get('/api/review/news/')
        self.assertIn(resp.status_code, (401, 403))

    def test_author_can_resubmit_rejected_news(self):
        pending = News.objects.create(
            title='被驳回', content='<p>内容够长了</p>', author=self.user,
            status=News.StatusChoices.REJECTED, reject_reason='不够清晰')
        self.client.force_login(self.user)
        resp = self.client.post(
            '/api/news/%s/edit/' % pending.pk,
            json.dumps({'title': '修改后的标题', 'content': '<p>修改后的正文内容</p>'}),
            content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        pending.refresh_from_db()
        self.assertEqual(pending.status, News.StatusChoices.PENDING)
        self.assertEqual(pending.reject_reason, '')

    def test_submit_rejects_missing_category_ids(self):
        self.client.force_login(self.user)
        resp = self.client.post(
            '/api/submit/',
            json.dumps({'title': '新投稿', 'content': '<p>正文内容够长</p>',
                        'category_ids': [999999]}),
            content_type='application/json')
        self.assertEqual(resp.status_code, 400)


class PageRenderTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('author2', 'a2@example.com', 'Str0ngPass!23')
        News.objects.create(title='页面测试', content='<p>正文内容够长</p>',
                            author=self.user, status=News.StatusChoices.APPROVED)

    def test_pages_render(self):
        for url in ['/', '/all-news/', '/forum/', '/links/', '/login/', '/register/']:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_category_redirects_to_filtered_list(self):
        cat = Category.objects.create(name='分类B')
        resp = self.client.get('/category/%s/' % cat.pk)
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/all-news/?category=', resp['Location'])


    def test_edit_page_renders(self):
        news = News.objects.create(
            title='待修改', content='<p>正文内容够长</p>', author=self.user,
            status=News.StatusChoices.REJECTED, reject_reason='原因说明')
        self.client.force_login(self.user)
        resp = self.client.get('/user/posts/%s/edit/' % news.pk)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'editNewsData')

    def test_foreign_author_cannot_open_edit_page(self):
        other = User.objects.create_user('other', 'o@example.com', 'Str0ngPass!23')
        news = News.objects.create(
            title='别人的', content='<p>正文内容够长</p>', author=other,
            status=News.StatusChoices.REJECTED)
        self.client.force_login(self.user)
        resp = self.client.get('/user/posts/%s/edit/' % news.pk)
        self.assertEqual(resp.status_code, 302)

    def test_review_page_requires_staff(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get('/review/').status_code, 302)

    def test_review_page_for_staff(self):
        admin = User.objects.create_superuser('boss', 'boss@example.com', 'Str0ngPass!23')
        self.client.force_login(admin)
        self.assertEqual(self.client.get('/review/').status_code, 200)

    def test_logged_in_pages_render(self):
        self.client.force_login(self.user)
        for url in ['/user/posts/', '/user/reports/', '/user/history/',
                    '/user/notifications/', '/submit/']:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)


class ReviewActionTests(TestCase):
    def setUp(self):
        self.author = User.objects.create_user('wa', 'wa@example.com', 'Str0ngPass!23')
        self.admin = User.objects.create_superuser('boss2', 'boss2@example.com', 'Str0ngPass!23')
        self.news = News.objects.create(
            title='待审稿件', content='<p>正文内容够长</p>', author=self.author,
            status=News.StatusChoices.PENDING)

    def test_approve_writes_audit_log_and_notification(self):
        from content_control.models import OperationLog
        from interaction.models import Notification

        self.client.force_login(self.admin)
        resp = self.client.post(
            '/api/review/news/%s/action/' % self.news.pk,
            json.dumps({'action': 'approve'}),
            content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        self.news.refresh_from_db()
        self.assertEqual(self.news.status, News.StatusChoices.APPROVED)
        self.assertTrue(OperationLog.objects.filter(
            target_type='news', target_id=self.news.pk).exists())
        self.assertTrue(Notification.objects.filter(user=self.author).exists())

    def test_non_staff_cannot_review(self):
        self.client.force_login(self.author)
        resp = self.client.post(
            '/api/review/news/%s/action/' % self.news.pk,
            json.dumps({'action': 'approve'}),
            content_type='application/json')
        self.assertIn(resp.status_code, (401, 403))


class FrontendWiringTests(TestCase):
    """回归测试：按钮必须真的绑定了事件，不能只是画出来的 DOM。"""

    def setUp(self):
        self.user = User.objects.create_user('wired', 'wired@example.com', 'Str0ngPass!23')
        self.admin = User.objects.create_superuser('boss3', 'boss3@example.com', 'Str0ngPass!23')
        self.news = News.objects.create(
            title='举报测试', content='<p>正文内容够长</p>', author=self.user,
            status=News.StatusChoices.APPROVED)

    def test_review_cancel_button_is_wired(self):
        self.client.force_login(self.admin)
        html = self.client.get('/review/').content.decode()
        self.assertIn('id="cancelReject"', html)
        self.assertNotIn('onclick="closeRejectDialog()"', html)
        self.assertIn("getElementById('cancelReject')", html)
        self.assertIn("e.target === dialogEl", html)

    def test_detail_report_button_is_wired(self):
        html = self.client.get('/news/%s/' % self.news.pk).content.decode()
        self.assertIn('id="reportBtn"', html)
        self.assertIn('data-auth="0"', html)
        self.assertIn("getElementById('reportBtn')", html)
        self.assertIn('/api/reports/create/', html)
