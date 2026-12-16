"""开发入口：python run.py
端口与监听地址可用环境变量 HOST / PORT 覆盖（start.sh --dev --port 5050）。
"""
import os

from app import create_app

app = create_app()

if __name__ == "__main__":
    if app.config["PRODUCTION"]:
        raise RuntimeError("请使用 wsgi.py")
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "5000"))
    app.run(host=host, port=port, debug=True)
