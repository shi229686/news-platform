import json

from django.test import TestCase

from accounts.models import User
from interaction.models import Comment, Report
from news.models import News


class ViewLogTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('viewer', 'v@example.com', 'Str0ngPass!23')
        self.news = News.objects.create(
            title='浏览量测试', content='<p>正文内容够长</p>',
            author=self.user, status=News.StatusChoices.APPROVED)
        self.client.force_login(self.user)

    def test_view_log_is_idempotent(self):
        first = self.client.post('/api/view-log/',
                                 json.dumps({'news_id': self.news.pk}),
                                 content_type='application/json')
        second = self.client.post('/api/view-log/',
                                  json.dumps({'news_id': self.news.pk}),
                                  content_type='application/json')
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertTrue(first.json()['data']['recorded'])
        self.assertFalse(second.json()['data']['recorded'])

    def test_anonymous_view_log_works(self):
        self.client.logout()
        resp = self.client.post('/api/view-log/',
                                json.dumps({'news_id': self.news.pk}),
                                content_type='application/json')
        self.assertEqual(resp.status_code, 200)


class CommentTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('commenter', 'c@example.com', 'Str0ngPass!23')
        self.client.force_login(self.user)

    def test_comment_goes_to_moderation(self):
        resp = self.client.post('/api/comments/create/',
                                json.dumps({'content': '这是一条评论'}),
                                content_type='application/json')
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Comment.objects.get().status, Comment.StatusChoices.PENDING)

    def test_reply_must_belong_to_same_thread(self):
        a = News.objects.create(title='A', content='<p>内容够长</p>',
                                author=self.user, status='approved')
        b = News.objects.create(title='B', content='<p>内容够长</p>',
                                author=self.user, status='approved')
        parent = Comment.objects.create(content='父评论', user=self.user, news=a,
                                        status=Comment.StatusChoices.APPROVED)
        resp = self.client.post('/api/comments/create/',
                                json.dumps({'content': '回复', 'news_id': b.pk,
                                            'parent_id': parent.pk}),
                                content_type='application/json')
        self.assertEqual(resp.status_code, 400)

    def test_comment_list_paginates(self):
        News.objects.create(title='C', content='<p>内容够长</p>',
                            author=self.user, status='approved')
        for i in range(25):
            Comment.objects.create(content='留言%s' % i, user=self.user,
                                   status=Comment.StatusChoices.APPROVED)
        data = self.client.get('/api/comments/?page=1').json()['data']
        self.assertEqual(len(data['comments']), 20)
        self.assertTrue(data['has_next'])
        self.assertEqual(data['total'], 25)


class ReportTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user('reporter', 'r@example.com', 'Str0ngPass!23')
        self.client.force_login(self.user)
        self.news = News.objects.create(title='D', content='<p>内容够长</p>',
                                        author=self.user, status='approved')

    def test_duplicate_report_is_rejected(self):
        payload = json.dumps({'target_type': 'news', 'target_id': self.news.pk,
                              'reason': '内容重复'})
        first = self.client.post('/api/reports/create/', payload,
                                 content_type='application/json')
        second = self.client.post('/api/reports/create/', payload,
                                  content_type='application/json')
        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 400)
        self.assertEqual(Report.objects.count(), 1)

    def test_report_unknown_target_is_rejected(self):
        resp = self.client.post('/api/reports/create/',
                                json.dumps({'target_type': 'news', 'target_id': 999999,
                                            'reason': '不存在'}),
                                content_type='application/json')
        self.assertEqual(resp.status_code, 400)


class AdminEndpointTests(TestCase):
    def test_dashboard_stats_requires_staff(self):
        resp = self.client.get('/api/admin/stats/')
        self.assertIn(resp.status_code, (401, 403))

    def test_dashboard_stats_for_staff(self):
        admin = User.objects.create_superuser('root', 'root@example.com', 'Str0ngPass!23')
        self.client.force_login(admin)
        resp = self.client.get('/api/admin/stats/')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('user_count', resp.json()['data'])
