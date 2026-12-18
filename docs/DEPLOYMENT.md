# 部署与运维

本文以 **Linux + Nginx + Gunicorn + systemd + MySQL + Redis** 为例。仓库里的
`deploy.sh⟫ / `news_platform.service⟫ / `news_platform_nginx.conf⟫ 是**可参考的示例**，
路径统一以 `/srv/news_platform⟫ 为例，实际请按自己的目录 / 域名修改。

## 0. 组件

| 组件 | 建议 |
| --- | --- |
| Python | 3.11+ |
| MySQL | 5.7+（utf8mb4） |
| Redis | 6+（缓存，生产建议配置） |
| Nginx | 反向代理 + 静态文件 |
| Gunicorn | 默认 3 worker × 4 threads（gthread） |
| systemd | 进程守护 |

一台 2 vCPU / 2 GB 的机器可以跑起来（gthread 模式比多 sync worker 省内存）。

## 1. 放置代码并创建虚拟环境

~~~bash
sudo mkdir -p /srv/news_platform
sudo chown "$USER" /srv/news_platform
git clone https://github.com/<your-name>/news-platform.git /srv/news_platform
cd /srv/news_platform

python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt
~~~

## 2. 配置环境变量

~~~bash
cp .env.example .env
chmod 600 .env
~~~

编辑 `.env⟫（生产示例）：

~~~dotenv
DJANGO_SECRET_KEY=<足够长的随机字符串>
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=news.example.com,www.news.example.com
CSRF_TRUSTED_ORIGINS=https://news.example.com,https://www.news.example.com
DB_ENGINE=django.db.backends.mysql
DB_NAME=news_platform
DB_USER=news_user
DB_PASSWORD=<数据库密码>
DB_HOST=127.0.0.1
DB_PORT=3306
REDIS_URL=redis://127.0.0.1:6379/1
SITE_NAME=资讯头条
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=noreply@example.com
EMAIL_HOST_PASSWORD=<SMTP 授权码>
DEFAULT_FROM_EMAIL=noreply@example.com
~~~

可选：备案号 `ICP_BEIAN⟫ / `POLICE_BEIAN⟫（留空则页脚不显示）；媒体走 COS 时配置 `COS_REGION⟫ / `COS_BUCKET⟫ / `COS_SECRET_ID⟫ / `COS_SECRET_KEY⟫ / `CDN_DOMAIN⟫，或写 `.env.cos⟫（同样不要提交）。

## 3. 数据库

~~~sql
CREATE DATABASE news_platform CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'news_user'@'127.0.0.1' IDENTIFIED BY 'change-this-password';
GRANT ALL PRIVILEGES ON news_platform.* TO 'news_user'@'127.0.0.1';
FLUSH PRIVILEGES;
~~~

~~~bash
./venv/bin/python manage.py migrate --noinput
./venv/bin/python manage.py collectstatic --noinput
./venv/bin/python manage.py createsuperuser
~~~

> PowerShell / Windows 下用 `venv\Scripts\python.exe⟫。

## 4. Gunicorn 与 systemd

`gunicorn_config.py⟫ 读取 `APP_DIR⟫（默认当前工作目录）作为 chdir / 日志目录：

- `GUNICORN_WORKERS⟫（默认 3）、`GUNICORN_THREADS⟫（默认 4）
- 绑定 `127.0.0.1:8001⟫；访问日志写到 `logs/gunicorn_access.log⟫

示例服务（见 `news_platform.service⟫）：

~~~ini
[Unit]
Description=资讯头条 Gunicorn 服务
After=network.target mysql.service redis.service

[Service]
Type=notify
User=www-data
Group=www-data
WorkingDirectory=/srv/news_platform
EnvironmentFile=/srv/news_platform/.env
ExecStart=/srv/news_platform/venv/bin/gunicorn -c /srv/news_platform/gunicorn_config.py config.wsgi:application
ExecReload=/bin/kill -s HUP $MAINPID
ExecStop=/bin/kill -s TERM $MAINPID
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
~~~

~~~bash
sudo cp news_platform.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now news_platform
sudo systemctl status news_platform --no-pager
~~~

> 如果用非 root 用户运行，确保该用户对 `logs/⟫、`staticfiles/⟫、`media/⟫、`.secret_key⟫ 有读写权限。

## 5. Nginx

参考 `news_platform_nginx.conf⟫：

- `server_name⟫ 换成自己的域名
- `alias⟫ 指向 `/srv/news_platform/staticfiles/⟫ 与 `/srv/news_platform/media/⟫
- `location /⟫ 反代到 `127.0.0.1:8001⟫，设置 `Host⟫、`X-Forwarded-Proto⟫ 等
- 上传体积：`client_max_body_size 50M;⟫（封面 / 图片）
- HTTPS：用 certbot 或云厂商证书，在 443 server 块里同样配置

~~~bash
sudo nginx -t && sudo systemctl reload nginx
curl -I https://news.example.com/
~~~

## 6. 定时任务与日志轮转

~~~cron
# /etc/cron.d/news_platform
0 3 * * * root cd /srv/news_platform && ./venv/bin/python manage.py cleanup_view_logs >> logs/cron.log 2>&1
~~~

日志轮转示例（logrotate）见 `deploy.sh⟫ 中段；Gunicorn / Django 日志位于 `logs/⟫。
保证 `logs/⟫ 目录存在且可写（settings 会主动创建）。

## 7. 升级

~~~bash
cd /srv/news_platform
git pull
./venv/bin/pip install -r requirements.txt
./venv/bin/python manage.py migrate --noinput
./venv/bin/python manage.py collectstatic --noinput
sudo systemctl restart news_platform
~~~

静态资源文件名带哈希（ManifestStaticFilesStorage），collectstatic 后旧文件可保留。

## 8. 可选：腾讯云 COS

设置 `COS_BUCKET⟫ / `COS_SECRET_ID⟫ / `COS_SECRET_KEY⟫（或 `.env.cos⟫）后 `config/cos_storage.py⟫ 会自动启用 COS 存储与 `CDN_DOMAIN⟫ 拼接 URL；未配置则回退本地 `media/⟫。

~~~bash
./venv/bin/python manage.py migrate_media_to_cos
~~~

## 9. 示例脚本

`deploy.sh⟫ 是新机初始化的**参考流程**（系统依赖、MySQL 建库、venv、migrate、systemd、Nginx、cron）。执行前请先阅读，并把
`PROJECT_DIR="/srv/news_platform"⟫、日志路径、域名等改成自己的环境。

## 10. 排查

~~~bash
systemctl status news_platform
journalctl -u news_platform -n 100 --no-pager
tail -n 100 /srv/news_platform/logs/gunicorn_error.log
tail -n 100 /srv/news_platform/logs/django.log
./venv/bin/python manage.py check
~~~

| 症状 | 排查 |
| --- | --- |
| 502 Bad Gateway | Gunicorn 没起、端口不一致、`logs/⟫ 不可写 |
| 400 DisallowedHost | `DJANGO_ALLOWED_HOSTS⟫ 没加域名 |
| 403 CSRF | `CSRF_TRUSTED_ORIGINS⟫ 没配 https 源 |
| 静态 404 | 没 `collectstatic⟫，或 nginx alias 路径错 |
| 验证码收不到 | SMTP 配置 / 授权码 / 端口 587 / 防火墙 |
| 页面没样式 | Manifest 静态文件未生成（DEBUG=False 时必须 collectstatic） |
