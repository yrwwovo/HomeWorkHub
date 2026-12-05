@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo [1/4] 创建虚拟环境...
  python -m venv .venv || goto :error
)

echo [2/4] 安装依赖...
".venv\Scripts\python.exe" -m pip install -q -r requirements.txt || goto :error

echo [3/4] 初始化数据库（幂等）...
".venv\Scripts\python.exe" -m flask --app wsgi:app init-db || goto :error

if /i "%1"=="--seed" (
  echo 写入演示数据...
  ".venv\Scripts\python.exe" -m flask --app wsgi:app seed-demo --reset || goto :error
)

echo [4/4] 启动服务：http://127.0.0.1:5000
start "" http://127.0.0.1:5000
".venv\Scripts\python.exe" wsgi.py
goto :eof

:error
echo 启动失败，请检查上面的错误信息。
pause
exit /b 1
