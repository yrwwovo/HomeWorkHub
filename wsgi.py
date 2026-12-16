"""WSGI / 生产入口。

开发：python run.py
生产：python wsgi.py   （waitress，默认 127.0.0.1:5000，可用 HOST/PORT 环境变量覆盖）
或：  waitress-serve --listen=127.0.0.1:5000 wsgi:app
"""
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    from waitress import serve

    host = "127.0.0.1" if app.config["PRODUCTION"] else os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    print(f" * HomeworkHub 正在运行： http://{host}:{port}")
    serve(app, host=host, port=port, threads=8, clear_untrusted_proxy_headers=not app.config["PRODUCTION"])
