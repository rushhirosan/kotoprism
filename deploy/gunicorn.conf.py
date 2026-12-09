# 上演締切(90秒)より長いタイムアウトにする。アクセスログは出さない（生IPをアプリ側に残さない）。
# 1GB VPS お試し向けに workers=1（本番で余裕があれば 2 に戻す）。
bind = "127.0.0.1:8000"
workers = 1
threads = 4
timeout = 120
graceful_timeout = 30
accesslog = None
errorlog = "-"
loglevel = "warning"
