import os

bind = "127.0.0.1:8001"

# The box has 2 vCPU / ~1.9 GB. Five sync workers cost ~400 MB and the
# 'threads' setting was ignored under the sync worker class. gthread gives
# concurrency per worker at a fraction of the memory.
workers = int(os.environ.get("GUNICORN_WORKERS", "3"))
worker_class = "gthread"
threads = int(os.environ.get("GUNICORN_THREADS", "4"))
preload_app = True

max_requests = 2000
max_requests_jitter = 100

timeout = 60
graceful_timeout = 30
keepalive = 5

_APP_DIR = os.environ.get("APP_DIR", os.getcwd())
chdir = _APP_DIR
pythonpath = _APP_DIR
wsgi_app = "config.wsgi:application"

pidfile = "/tmp/gunicorn_news_platform.pid"
accesslog = os.path.join(_APP_DIR, "logs", "gunicorn_access.log")
errorlog = os.path.join(_APP_DIR, "logs", "gunicorn_error.log")
loglevel = "info"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s" %(D)s'

user = None
group = None
umask = 0o022
