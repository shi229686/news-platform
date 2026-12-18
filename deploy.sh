#!/bin/bash
# Bootstrap script for a fresh server. Safe to re-run (idempotent steps).
set -euo pipefail

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'
log_info()  { echo -e "$GREEN[INFO]$NC $1"; }
log_warn()  { echo -e "$YELLOW[WARN]$NC $1"; }
log_error() { echo -e "$RED[ERROR]$NC $1"; }
log_step()  { echo -e "\n$BLUE==================================================$NC"; echo -e "$BLUE$1$NC"; echo -e "$BLUE==================================================$NC"; }

PROJECT_DIR="/srv/news_platform"
VENV_DIR="$PROJECT_DIR/venv"
ENV_FILE="$PROJECT_DIR/.env"

log_step "第一步：检查运行环境"
if [ "$(id -u)" != "0" ]; then
    log_error "请使用 root 用户运行：sudo bash deploy.sh"
    exit 1
fi
if [ ! -f "$ENV_FILE" ]; then
    log_error "缺少 $ENV_FILE，请先填写配置"
    exit 1
fi
chmod 600 "$ENV_FILE"

log_step "第二步：安装系统依赖"
dnf install -y python3-pip python3-devel gcc mysql-server nginx redis logrotate || true

log_step "第三步：启动 MySQL / Redis"
systemctl enable --now mysqld || systemctl enable --now mysql
systemctl enable --now redis

log_step "第四步：创建数据库"
DB_PASSWORD=$(openssl rand -base64 18 | tr -d '/+=' | head -c 24)
mysql -u root <<SQL
CREATE DATABASE IF NOT EXISTS rmws CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'rmws_user'@'localhost' IDENTIFIED BY '$DB_PASSWORD';
GRANT ALL PRIVILEGES ON rmws.* TO 'rmws_user'@'localhost';
FLUSH PRIVILEGES;
SQL
log_info "数据库用户 rmws_user 已创建，密码：$DB_PASSWORD"
log_warn  "请把 DB_PASSWORD 写入 $ENV_FILE（脚本不会自动覆盖已有配置）"

log_step "第五步：Python 虚拟环境"
if [ ! -d "$VENV_DIR" ]; then
    python3 -m venv "$VENV_DIR"
fi
"$VENV_DIR/bin/pip" install --upgrade pip setuptools wheel
"$VENV_DIR/bin/pip" install -r "$PROJECT_DIR/requirements.txt"

log_step "第六步：日志目录与日志轮转"
mkdir -p "$PROJECT_DIR/logs"
cat > /etc/logrotate.d/rmws <<'LOGROTATE'
/srv/news_platform/logs/*.log {
    daily
    rotate 14
    missingok
    notifempty
    compress
    delaycompress
    copytruncate
    su root root
}
/var/log/nginx/news_platform*.log {
    daily
    rotate 14
    missingok
    notifempty
    compress
    delaycompress
    copytruncate
    su www www
}
LOGROTATE

log_step "第七步：数据库迁移"
cd "$PROJECT_DIR"
# 迁移文件属于代码仓库，服务器上不要执行 makemigrations
"$VENV_DIR/bin/python" manage.py migrate --noinput

log_step "第八步：收集静态文件"
"$VENV_DIR/bin/python" manage.py collectstatic --noinput

log_step "第九步：安装 systemd 服务"
cp -f "$PROJECT_DIR/news_platform.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable news_platform.service
systemctl restart news_platform.service
sleep 3
systemctl --no-pager --lines=0 status news_platform.service || true

log_step "第十步：配置 Nginx"
# 宝塔面板的 vhost 目录优先，退回到通用目录
NGINX_DIR="/www/server/panel/vhost/nginx"
if [ ! -d "$NGINX_DIR" ]; then
    NGINX_DIR="/etc/nginx/conf.d"
fi
cp -f "$PROJECT_DIR/news_platform_nginx.conf" "$NGINX_DIR/rmws.conf"
sed -i 's|你的域名.com www.你的域名.com 你的服务器IP|_|' "$NGINX_DIR/rmws.conf"
log_warn "请手动编辑 $NGINX_DIR/rmws.conf，把 server_name 改成真实域名/IP"
nginx -t && systemctl reload nginx || log_error "Nginx 配置测试失败，请检查"

log_step "第十一步：防火墙"
if command -v firewall-cmd >/dev/null 2>&1; then
    firewall-cmd --permanent --add-service=http  >/dev/null 2>&1 || true
    firewall-cmd --permanent --add-service=https >/dev/null 2>&1 || true
    firewall-cmd --reload >/dev/null 2>&1 || true
fi

log_step "第十二步：定时任务"
cat > /etc/cron.d/rmws <<'CRON'
0 3 * * * root cd /srv/news_platform && ./venv/bin/python manage.py cleanup_view_logs >> logs/cron.log 2>&1
CRON
chmod 644 /etc/cron.d/rmws

log_step "部署完成"
echo "  项目路径: $PROJECT_DIR"
echo "  Gunicorn: 127.0.0.1:8001"
echo "  常用命令:"
echo "    systemctl restart news_platform"
echo "    tail -f $PROJECT_DIR/logs/gunicorn_error.log"
echo "    $VENV_DIR/bin/python manage.py createsuperuser"
