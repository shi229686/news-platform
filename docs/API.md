# API 一览

所有接口位于 `/api/⟫ 前缀下（控制台接口在 `/console/api/⟫ 下）。完整参数、校验与返回以源码为准：
`accounts/views.py⟫、`news/views.py⟫、`interaction/views.py⟫、`library/views.py⟫、`console/views.py⟫。

## 认证

- **浏览器（页面内 fetch）**：Session Cookie + CSRF。模板里输出 `{% csrf_token %}⟫（或从 `csrftoken⟫ Cookie 读取），请求头带 `X-CSRFToken⟫。
- **外部客户端**：JWT `Authorization: Bearer <access_token>⟫；`POST /api/login/⟫ 返回 `token⟫（access）与 `refresh⟫。
- 默认权限为 `IsAuthenticated⟫；公开接口显式声明 `AllowAny⟫。

典型响应：

~~~json
{ "code": 200, "message": "ok", "data": { } }
~~~

## 账号 `/api/⟫

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/api/register/⟫ | 注册（需邮箱验证码） |
| POST | `/api/login/⟫ | 登录，返回 `token⟫ / `refresh⟫ / `user⟫ |
| POST | `/api/send-verification-code/⟫ | 发送注册邮箱验证码 |
| POST | `/api/send-reset-code/⟫ | 发送重置密码验证码 |
| POST | `/api/reset-password/⟫ | 用验证码重置密码 |
| POST | `/api/send-change-email-code/⟫ | 修改邮箱验证码 |
| GET / PUT | `/api/user/profile/⟫ | 查看 / 更新个人资料 |
| POST | `/api/user/change-password/⟫ | 修改密码 |

## 资讯 `/api/⟫

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/news/⟫ | 资讯列表（分页；过滤参数见视图） |
| GET | `/api/news/<pk>/⟫ | 资讯详情 |
| POST | `/api/news/<pk>/like/⟫ | 点赞 / 取消点赞（登录） |
| POST | `/api/news/<pk>/edit/⟫ | 编辑自己的投稿 |
| POST | `/api/submit/⟫ | 提交投稿 |
| GET | `/api/tags/⟫ · `/api/categories/⟫ · `/api/collections/⟫ | 分类法列表 |
| GET | `/api/review/news/⟫ | 待审资讯（staff） |
| POST | `/api/review/news/<pk>/action/⟫ | 审核通过 / 驳回（staff） |
| POST | `/api/upload/image/⟫ | 上传图片（富文本 / 封面） |

## 互动 `/api/⟫

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/comments/⟫ | 评论列表（按资讯） |
| POST | `/api/comments/create/⟫ | 发表评论 / 回复 |
| POST | `/api/comments/<pk>/delete/⟫ | 删除评论 |
| POST | `/api/comments/<pk>/toggle-pin/⟫ | 评论置顶（staff） |
| POST | `/api/like/⟫ · `/api/like-comment/⟫ | 资讯 / 评论点赞 |
| POST | `/api/reports/create/⟫ | 举报（资讯 / 评论） |
| POST | `/api/view-log/⟫ | 浏览日志（用于历史） |
| GET | `/api/review/comments/⟫ · POST `/api/review/comments/<pk>/action/⟫ | 评论审核（staff） |
| GET | `/api/notifications/unread-count/⟫ | 未读通知数 |

## 其他 `/api/⟫

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/announcements/active/⟫ | 当前生效的公告 |
| GET | `/api/admin/stats/⟫ | 后台统计（staff） |
| GET | `/api/books/⟫ | 资料列表 |
| GET / POST | `/api/books/manage/⟫ | 书籍管理列表 / 新增（staff） |
| PUT / DELETE | `/api/books/manage/<pk>/⟫ | 书籍编辑 / 删除（staff） |

## 运营控制台 `/console/api/⟫

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/console/api/news/save/⟫ | 新建 / 保存资讯（含置顶、热门、状态） |
| POST | `/console/api/news/bulk/⟫ | 批量操作：`approve / offline / pending / pin / unpin / hot / unhot⟫；请求 `{ids:[...], action:""}⟫ |
| POST | `/console/api/reports/<pk>/⟫ | 处理举报（resolve / dismiss + feedback） |
| POST | `/console/api/books/<pk>/toggle/⟫ | 书籍上架 / 推荐切换 |

## 限流

| 作用域 | 速率 |
| --- | --- |
| anon | 100 / 小时 |
| login | 5 / 分钟 |
| code | 2 / 分钟 |
| register | 3 / 小时 |
| password_reset | 3 / 小时 |

> 另有视图级别的频率校验（例如登录按 IP 5 分钟 20 次）。完整设置见 `config/settings.py⟫ 的 `REST_FRAMEWORK['DEFAULT_THROTTLE_RATES']⟫ 与视图中 `rate_ok(...)⟫ 调用。
