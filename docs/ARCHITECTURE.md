# 架构设计

## 1. 总览

~~~text
浏览器
  │  HTTPS
  ▼
Nginx（静态 /static /media，反向代理其余请求）
  │  HTTP 127.0.0.1:8001
  ▼
Gunicorn（gthread，默认 3 worker × 4 threads）
  │
  ▼
Django 5.2（SSR 页面 + DRF API + /console/ + /admin/）
  ├── MySQL 5.7+（业务数据）
  ├── Redis（缓存，生产推荐，可选）
  ├── SMTP（邮箱验证码）
  └── 腾讯云 COS（可选媒体存储）
~~~

项目由 10 个 Django app 组成，单仓库、单进程部署，没有前后端分离和构建流水线。

## 2. Django Apps

| App | 职责 |
| --- | --- |
| `accounts⟫ | 自定义用户 `User(AbstractUser)⟫、`EmailVerificationCode⟫、注册 / 登录 / 发码 / 重置密码 API 与页面 |
| `news⟫ | `News⟫、`Category⟫ / `Tag⟫ / `Collection⟫（通过 `NewsCategory⟫ 等中间表）、`Banner⟫、`Like⟫ / `GuestLike⟫、`ViewLog⟫、`BrowsingHistory⟫；首页 / 列表 / 详情 / 投稿视图与 API |
| `interaction⟫ | `Comment⟫（支持回复 / 置顶 / 状态）、`CommentLike⟫ / `GuestCommentLike⟫、`Report⟫、`Notification⟫ |
| `library⟫ | `BookCategory⟫、`BookSeries⟫、`Book⟫；书架、书籍 / 丛书详情、下载、管理页 |
| `announcement⟫ | `Announcement⟫ 公告（弹窗） |
| `content_control⟫ | `SensitiveWord⟫、`OperationLog⟫；HTML 净化器 `sanitizer.py⟫；敏感词中间件；管理命令 |
| `analytics⟫ | 统计（浏览 / 用户 / 内容） |
| `links⟫ | 友情链接 |
| `console⟫ | 独立运营控制台页面 + JSON API（`/console/…⟫），复用上述模型与服务 |
| `media_library⟫ | Admin 媒体库（图片列表、上传） |

配置与公共代码在 `config/⟫：`settings.py⟫ / `settings_test.py⟫、`urls.py⟫、中间件、速率限制、`cos_storage.py⟫、权限。

## 3. 数据模型（概要）

~~~mermaid
erDiagram
    User ||--o{ News : "author"
    User ||--o{ Comment : "author"
    User ||--o{ Report : "reporter"
    News }o--o{ Category : "NewsCategory"
    News }o--o{ Tag : "NewsTag"
    News }o--o{ Collection : "NewsCollection"
    News ||--o{ Comment : "comments"
    Comment ||--o{ Comment : "parent / replies"
    News ||--o{ Like : ""
    News ||--o{ ViewLog : ""
    Comment ||--o{ CommentLike : ""
    BookSeries ||--o{ Book : ""
    BookCategory ||--o{ Book : ""
~~~

主要字段（节选）：

- **News**：`title, content, cover_image, cover_images(JSON), video_url, author, status, is_pinned, is_hot, view_count, like_count, reject_reason, scheduled_at, event_period, event_year, created_at, updated_at⟫。索引：`(status, created_at)⟫、`(author, status)⟫、`(is_hot, created_at)⟫、`scheduled_at⟫。
- **Banner**：`image, title, link_url, sort_order, is_active⟫。
- **Comment**：`news, user, content, parent, status, is_pinned, like_count, created_at⟫。
- **Book**：`title, author, category, series, volume_order, cover_image, summary, download_url, local_file, source_name, extract_code, is_published, is_featured, sort_order, view_count, download_count⟫。
- **EmailVerificationCode**：带 `attempts⟫ 等字段，一次性消费。

## 4. 请求处理

- **读路径**：Django 模板渲染 + 少量 JS fetch（点赞、评论、举报、论坛等）。
- **写路径**：DRF API（JSON），CSRF（Session）或 JWT Bearer。
- **后台**：`/console/⟫ 使用 `staff_required⟫ 装饰器，写操作走 `console/api/…⟫ JSON 接口；低频设置仍使用 Django Admin。
- **管理**：`/admin/⟫ 为 Django Admin；媒体库为自定义 Admin 页面。

### 中间件（`MIDDLEWARE⟫）

1. `corsheaders.middleware.CorsMiddleware⟫
2. `django.middleware.security.SecurityMiddleware⟫
3. `config.middleware.CacheControlMiddleware⟫ — 对 HTML 响应设置 `Cache-Control: no-cache⟫ 等
4. `config.middleware.GuestIdMiddleware⟫ — 游客点赞标识
5. Session / Common / Csrf / Auth / Messages / Clickjacking
6. `content_control.middleware.SensitiveWordMiddleware⟫ — 敏感词检查

## 5. 安全设计

- **默认拒绝**：`DEFAULT_PERMISSION_CLASSES=[IsAuthenticated]⟫，公开接口显式 `AllowAny⟫。
- **XSS**：服务端 `sanitize_html⟫ 基于 `bleach⟫ 白名单；CSS 属性白名单（`tinycss2⟫）；`iframe⟫ 仅 bilibili / youtube / vimeo；模板自动转义。
- **限流**：DRF throttle —— `anon 100/hour⟫、`login 5/min⟫、`code 2/min⟫、`register 3/hour⟫、`password_reset 3/hour⟫；`NUM_PROXIES=1⟫。
- **验证码**：`EmailVerificationCode⟫ 有 attempt 上限并一次性消费；发送限流。
- **Cookie / 传输**：`SESSION_COOKIE_HTTPONLY⟫、`SameSite=Lax⟫、非 DEBUG 时 Secure Cookie + HSTS + `SECURE_PROXY_SSL_HEADER⟫。
- **响应头**：`X-Frame-Options: DENY⟫、`nosniff⟫、Referrer-Policy。
- **其它**：CSRF token 在模板中下发（cookie + header）；redirect 校验；上传校验。

## 6. 缓存 / 性能

- `CACHES⟫ 使用 Redis（设置 `REDIS_URL⟫）；本地未设时回退 `LocMemCache⟫。缓存内容如公告、首页统计、站点上下文。
- `CONN_MAX_AGE=60⟫ 复用数据库连接；`CONN_HEALTH_CHECKS=True⟫。
- Gunicorn：`gthread⟫，`workers=3 threads=4⟫（可 env 调），`preload_app=True⟫，`max_requests=2000⟫。
- 静态文件：`ManifestStaticFilesStorage⟫ 哈希文件；Nginx 对 `/static/⟫ 设 `expires 30d; immutable⟫。
- 页面列表查询使用 `select_related⟫ / `prefetch_related⟫ / 分页；卡片摘要与阅读时长在视图里一次计算。
- `USE_ETAGS=True⟫；`CacheControlMiddleware⟫。

## 7. 前端结构

- `templates/base.html⟫：读者端壳层（顶部导航、移动端底部 Tab、公告、页脚），引入 `style.css⟫ → `ui.css⟫ → `tokens.css⟫ → `site.css⟫ → `reader.css⟫ → `pages.css⟫。
- `tokens.css⟫：设计令牌（品牌色 #2563eb、背景 #f6f7f9、文字 #111827、系统无衬线字体等）；旧变量映射到新令牌。
- `reader.css⟫：首页（Hero 轮播、今日推荐、最新资讯、热门榜、资料书架、侧栏小轮播）与文章详情的版式。
- `pages.css⟫：所有资讯（chips、卡片）、友情链接、认证页、留言广场、书架样式。
- `console.css⟫：README 中展示的运营控制台。
- JS：`reader.js⟫（Hero 轮播 / 小轮播 / 字号）、`console*.js⟫、`rich-editor.js⟫、`ui.js⟫、`main.js⟫、`carousel.js⟫。
- 无打包步骤：`static/⟫ 下为源码文件，Django staticfiles 处理哈希。

## 8. 测试

`config/settings_test.py⟫：从 `settings.py⟫ 导入后覆盖：
- SQLite `:memory:⟫、`CONN_MAX_AGE=0⟫
- `LocMemCache⟫
- `MD5PasswordHasher⟫（加速）
- 内存邮件后端
- 普通 `StaticFilesStorage⟫

运行：`python manage.py test --settings=config.settings_test⟫ — 61 个测试。
