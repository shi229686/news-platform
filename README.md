# 资讯头条 · News Platform

> 基于 Django 5.2 的中文资讯发布、互动与内容运营平台：读者端 + 独立运营控制台 + REST API，开箱即用。

![Django](https://img.shields.io/badge/Django-5.2-092E20?logo=django&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-blue.svg)
![Tests](https://img.shields.io/badge/tests-61%20passed-success)

![首页](docs/screenshots/home.jpg)

## 简介

**资讯头条**是一个综合资讯发布平台：读者可以浏览资讯（图文 / 表格 / 图集 / 视频）、点赞评论、参与留言广场、在资料书架下载资料，也可以注册账号并在线投稿；管理员在**独立的运营控制台** `/console/⟫ 里完成审核、编辑、置顶/热门、书籍与用户管理。

项目使用**服务端渲染**（Django Templates + 原生 JS 渐进增强），没有 Node 构建步骤；Font Awesome、Bootstrap Icons、Bootstrap CSS 等前端依赖全部**自托管**，不依赖外部 CDN，国内服务器可以直接部署。

## 目录

- [功能一览](#功能一览)
- [界面预览](#界面预览)
- [技术栈](#技术栈)
- [快速开始](#快速开始)
- [配置项](#配置项)
- [测试](#测试)
- [部署](#部署)
- [项目结构](#项目结构)
- [文档](#文档)
- [贡献与安全](#贡献与安全)
- [许可证](#许可证)

## 功能一览

### 读者端

| 模块 | 说明 |
| --- | --- |
| 首页 | Hero 轮播（置顶文章，最多 4 篇，6 秒自动 / 圆点 / 箭头 / 移动端滑动 / 悬停暂停）、**今日推荐**、**最新资讯**、**热门榜**、**资料书架**、侧栏小轮播（Banner） |
| 所有资讯 `/all-news/⟫ | 关键词搜索；分类 / 年代 / 标签 / 合集筛选；最新发布、最热（再次点击切换正序 / 逆序）；分页卡片流 |
| 资讯详情 `/news/<id>/⟫ | 富文本正文（服务端净化）、封面 / 图集 / 视频、标签、相关推荐、点赞、举报、评论与回复（点赞 / 置顶 / 删除）、正文字号三档（本地记忆） |
| 留言广场 `/forum/⟫ | 登录后发帖、回复、点赞；最新 / 最热排序；双列 / 单列布局切换 |
| 资料书架 `/books/⟫ | 精选 / 全部、搜索、分类、丛书与分册、资料详情、下载 |
| 投稿 `/submit/⟫ | 富文本编辑器、封面上传 / URL、视频 URL、分类 / 标签 / 合集、事件年代 / 年份、定时发布、草稿 / 提交审核；「我的投稿」可修改被驳回稿件 |
| 个人中心 | 我的投稿、我的留言、浏览历史、系统通知、我的举报、个人资料与修改密码 |
| 账号 | 注册（邮箱验证码）、登录、退出、忘记密码（验证码重置） |
| 其他 | 全站公告弹窗、友情链接、顶部搜索、移动端底部 Tab 导航、PWA manifest / Service Worker |

### 运营控制台 `/console/⟫（仅 staff）

- **总览**：数据卡片、待处理事项入口
- **待办**：资讯 / 评论 / 举报三类队列，支持通过、驳回、删除等操作
- **资讯**：状态 chips、置顶 / 热门 chips、分类 / 标签 / 合集下拉、搜索（标题 / 作者 / 编号）、按创建 / 更新 / 浏览排序并可切换正序 / 逆序、行内「置顶 / 热门」一键切换、批量操作、编辑后保留筛选（next）
- **书籍 / 用户 / 分类·标签·合集**；**素材库**；**设置**（公告、轮播图、敏感词、友链等沿用 Django Admin 入口）

### 接口

- REST API（Django REST Framework）：JWT + Session 双认证；默认权限 `IsAuthenticated⟫（公开接口显式 `AllowAny⟫）；全局限流。
- 接口一览见 [docs/API.md](docs/API.md)。

### 安全 · 内容合规 · 性能

- 富文本服务端净化：`bleach⟫ + CSS 白名单 + iframe 仅允许 Bilibili / YouTube / Vimeo 域名。
- 敏感词中间件；登录 / 验证码 / 注册 / 重置限流；邮箱验证码一次性消费与尝试次数限制。
- Cookie Secure / HttpOnly / SameSite、HSTS、`X-Frame-Options: DENY⟫、`nosniff⟫、Referrer-Policy。
- Redis 缓存、数据库连接复用、Gunicorn gthread 并发、Manifest 静态文件哈希、Nginx 长缓存。

## 界面预览

> 以下截图使用**虚构的演示数据**生成（示例文章、人物、书籍、封面图片均为随机虚构），不代表任何真实站点内容。

| 首页 | 文章详情 |
| --- | --- |
| ![首页](docs/screenshots/home.jpg) | ![文章详情](docs/screenshots/detail.jpg) |

| 所有资讯 | 运营控制台 · 资讯管理 |
| --- | --- |
| ![所有资讯](docs/screenshots/all-news.jpg) | ![控制台资讯](docs/screenshots/console-news.jpg) |

| 留言广场 | 资料书架 |
| --- | --- |
| ![留言广场](docs/screenshots/forum.jpg) | ![资料书架](docs/screenshots/books.jpg) |

| 控制台总览 | 手机端 |
| --- | --- |
| ![控制台总览](docs/screenshots/console-overview.jpg) | ![手机端](docs/screenshots/m-home.jpg) |

更多截图见 `docs/screenshots/⟫。

## 技术栈

- **后端**：Python 3.11+ · Django 5.2 · Django REST Framework · SimpleJWT · bleach · Pillow
- **数据**：MySQL 5.7+（生产）/ SQLite（开发与测试）· Redis（可选，生产建议）
- **部署**：Gunicorn（gthread）· Nginx · systemd · logrotate
- **前端**：Django 模板 + 原生 JavaScript（无打包步骤）· CSS 设计令牌 `tokens.css⟫ · 自托管 Font Awesome / Bootstrap Icons / Bootstrap CSS
- **可选**：腾讯云 COS（媒体存储 + CDN，`config/cos_storage.py⟫）

## 快速开始

### 1. 环境

- Python 3.11 及以上
- 可选：MySQL 5.7+ / Redis。**本地开发不装 MySQL / Redis 也能跑**（默认 SQLite + LocMemCache）

### 2. 安装

~~~bash
git clone https://github.com/<your-name>/news-platform.git
cd news-platform

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
~~~

编辑 `.env⟫，本地开发至少设置：

~~~dotenv
DJANGO_DEBUG=True
DJANGO_SECRET_KEY=change-me-to-a-long-random-string
~~~

（不设置 `DJANGO_SECRET_KEY⟫ 时首次运行会自动生成 `.secret_key⟫ 文件。）

### 3. 初始化

~~~bash
python manage.py migrate
python manage.py createsuperuser      # 控制台 / 后台登录用（is_staff）
python manage.py runserver
~~~

- 读者端：http://127.0.0.1:8000/
- 运营控制台：http://127.0.0.1:8000/console/
- Django Admin：http://127.0.0.1:8000/admin/

> 以 `DEBUG=False⟫ 跑本地时，先执行 `python manage.py collectstatic⟫，否则 Manifest 静态文件存储找不到哈希文件。

### 4. 演示数据（可选）

项目**不附带任何生产数据**。可在 Admin 中手动添加分类 / 标签 / 资讯；要让首页有内容，至少新建几篇「已通过」状态的资讯并设置 `cover_image⟫。

可运行以下命令创建默认敏感词（可选）：

~~~bash
python manage.py seed_sensitive_words
~~~

## 配置项

所有配置走环境变量；本地也可写进 `.env⟫（`config/settings.py⟫ 会加载）。完整示例见 [`.env.example⟫](.env.example)。

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `DJANGO_SECRET_KEY⟫ | 自动生成 `.secret_key⟫ | 生产环境必须显式设置 |
| `DJANGO_DEBUG⟫ | `False⟫ | 本地开发设 `True⟫ |
| `DJANGO_ALLOWED_HOSTS⟫ | `localhost,127.0.0.1⟫ | 逗号分隔；自动补 `www.⟫ 变体 |
| `CSRF_TRUSTED_ORIGINS⟫ | 由 ALLOWED_HOSTS 推导 | 如 `https://example.com⟫ |
| `CORS_ALLOWED_ORIGINS⟫ | 本地 8000 | 逗号分隔 |
| `DB_ENGINE⟫ | Django sqlite3 | 生产用 `django.db.backends.mysql⟫ |
| `DB_NAME⟫ / `DB_USER⟫ / `DB_PASSWORD⟫ / `DB_HOST⟫ / `DB_PORT⟫ | — | 数据库连接 |
| `DB_CONN_MAX_AGE⟫ | `60⟫ | 数据库连接复用秒数 |
| `REDIS_URL⟫ | 空 → LocMemCache | 生产建议 `redis://127.0.0.1:6379/1⟫ |
| `EMAIL_HOST⟫ / `EMAIL_PORT⟫ / `EMAIL_USE_TLS⟫ / `EMAIL_HOST_USER⟫ / `EMAIL_HOST_PASSWORD⟫ / `EMAIL_TIMEOUT⟫ | — | SMTP 发信（验证码） |
| `DEFAULT_FROM_EMAIL⟫ / `SERVER_EMAIL⟫ | EMAIL_HOST_USER | 发件人 |
| `SITE_NAME⟫ | 资讯头条 | 站点名 |
| `SITE_DESCRIPTION⟫ | 综合资讯发布平台 | 站点描述 |
| `ICP_BEIAN⟫ / `POLICE_BEIAN⟫ | 空 → 不显示 | 备案号（可选） |
| `COS_REGION⟫ / `COS_BUCKET⟫ / `COS_SECRET_ID⟫ / `COS_SECRET_KEY⟫ / `CDN_DOMAIN⟫ | 空 → 本地媒体 | 腾讯云 COS / CDN（可选） |
| `GUNICORN_WORKERS⟫ / `GUNICORN_THREADS⟫ | `3⟫ / `4⟫ | Gunicorn 并发 |
| `APP_DIR⟫ | 当前工作目录 | Gunicorn 的 chdir / 日志目录 |

> ⚠️ 不要提交 `.env⟫、`.env.cos⟫、`.secret_key⟫；仓库的 `.gitignore⟫ 已默认忽略。

## 测试

~~~bash
python manage.py test --settings=config.settings_test
~~~

测试配置：SQLite 内存库 + LocMemCache + 内存邮件后端（不读取、不污染生产数据），共 61 个测试。
GitHub Actions 已配置 CI（`.github/workflows/ci.yml⟫）。

## 部署

生产部署（Nginx + Gunicorn + systemd + MySQL + Redis）见 [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)。
仓库附有示例配置：`deploy.sh⟫、`news_platform.service⟫、`news_platform_nginx.conf⟫、`gunicorn_config.py⟫（其中的路径以 `/srv/news_platform⟫ 为例，请按实际部署目录修改）。

常用命令：

~~~bash
python manage.py migrate --noinput
python manage.py collectstatic --noinput
systemctl restart news_platform
~~~

## 项目结构

~~~text
.
├── config/                 # settings / urls / 中间件 / 限流 / COS 存储
├── accounts/               # 用户模型、邮箱验证码、登录注册 API 与页面
├── news/                   # 资讯、分类/标签/合集、Banner、点赞、浏览记录、投稿
├── interaction/            # 评论、回复、举报、通知
├── library/                # 资料书架、丛书、下载
├── announcement/           # 公告
├── content_control/        # 敏感词、操作日志、HTML 净化
├── analytics/              # 统计数据
├── links/                  # 友情链接
├── console/                # 运营控制台 /console/（staff）
├── media_library/          # Admin 媒体库
├── templates/              # 页面模板：base / pages / console / admin
├── static/                 # CSS 设计令牌、reader/pages/console、JS、vendor
├── docs/                   # 架构 / API / 部署 / 功能说明 / 截图
├── manage.py · requirements.txt · gunicorn_config.py
└── deploy.sh · news_platform.service · news_platform_nginx.conf
~~~

详细架构与数据模型见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)。

## 文档

- [功能说明 FEATURES.md](docs/FEATURES.md)
- [架构设计 ARCHITECTURE.md](docs/ARCHITECTURE.md)
- [API 一览 API.md](docs/API.md)
- [部署运维 DEPLOYMENT.md](docs/DEPLOYMENT.md)
- [更新日志 CHANGELOG.md](CHANGELOG.md)
- [贡献指南 CONTRIBUTING.md](CONTRIBUTING.md)
- [安全策略 SECURITY.md](SECURITY.md)

## 贡献与安全

欢迎提 Issue / Pull Request。提交前请阅读 [CONTRIBUTING.md](CONTRIBUTING.md)。
发现安全问题请按 [SECURITY.md](SECURITY.md) 私下告知，不要直接开公开 Issue。

## 许可证

[MIT License](LICENSE) © 2026 资讯头条 Contributors

## 赞赏

如果这个项目对你有帮助，欢迎请作者喝一杯咖啡。

<img src="shangzanma.png" alt="微信赞赏码" width="240">

## 致谢

- [Django](https://www.djangoproject.com/) · [Django REST Framework](https://www.django-rest-framework.org/) · [bleach](https://bleach.readthedocs.io/) · [Pillow](https://python-pillow.org/)
- 图标：[Font Awesome Free](https://fontawesome.com/) · [Bootstrap Icons](https://icons.getbootstrap.com/)
- 样式基础：[Bootstrap](https://getbootstrap.com/)（仅投稿编辑页使用）
