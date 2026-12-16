"""Run a fresh local demonstration without touching existing application data."""
from pathlib import Path
import os
import secrets
import sys
import tempfile

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))


def main():
    if os.getenv("HUB_ENV") == "production":
        raise SystemExit("请在独立演示环境中运行")
    for key in ("DATABASE_URL", "UPLOAD_ROOT", "TRASH_ROOT", "TMP_ROOT", "BACKUP_ROOT",
                "ADMIN_USERNAME", "ADMIN_PASSWORD", "MAX_CONTENT_LENGTH_MB"):
        os.environ.pop(key, None)
    folder = tempfile.mkdtemp(prefix="HomeworkHub-demo-")
    os.environ.update(HUB_INSTANCE=folder, SECRET_KEY=secrets.token_hex(32),
                      REQUIRE_ACTIVATION="0", SESSION_COOKIE_SECURE="0",
                      MIN_FREE_MB="512", CLASS_QUOTA_MB="10240")
    from app import create_app
    from waitress import serve
    app = create_app()
    result = app.test_cli_runner().invoke(args=["seed-demo"])
    if result.exception:
        raise result.exception
    print("仅供本机演示。模拟数据目录", folder)
    print("访问 http://127.0.0.1:5055  教师 t001  学生 202301003")
    print("按 Ctrl+C 停止。再次启动会创建新的模拟数据。", flush=True)
    serve(app, host="127.0.0.1", port=5055, threads=8)


if __name__ == "__main__":
    main()

