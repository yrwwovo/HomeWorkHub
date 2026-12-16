"""开发入口：python run.py"""
from app import create_app

app = create_app()

if __name__ == "__main__":
    if app.config["PRODUCTION"]:
        raise RuntimeError("请使用 wsgi.py")
    app.run(host="127.0.0.1", port=5000, debug=True)
