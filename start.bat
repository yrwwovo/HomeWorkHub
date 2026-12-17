@echo off
chcp 936 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0"
title 作业通 HomeworkHub - 本机演示

rem =============================================================
rem  作业通 HomeworkHub · Windows 一键启动
rem
rem    start.bat                 首次自动建虚拟环境、装依赖、建库，然后启动
rem    start.bat --seed          首次启动并写入演示数据
rem    start.bat --reset         清空并重建演示数据（演示前用）
rem    start.bat --port 5050     换端口
rem    start.bat --no-browser    不自动打开浏览器
rem    start.bat --dev           开发模式（改代码即时生效）
rem
rem  停止：关掉本窗口，或按 Ctrl + C
rem =============================================================

set "PORT=5000"
set "SEED=0"
set "RESET=0"
set "DEV=0"
set "OPENBROWSER=1"

:parse
if "%~1"=="" goto run
if /i "%~1"=="--seed"       goto opt_seed
if /i "%~1"=="--reset"      goto opt_reset
if /i "%~1"=="--dev"        goto opt_dev
if /i "%~1"=="--no-browser" goto opt_nobrowser
if /i "%~1"=="--port"       goto opt_port
if /i "%~1"=="--help"       goto usage
if /i "%~1"=="-h"           goto usage
echo [作业通] 未知参数：%~1（--help 查看用法）
exit /b 2

:opt_seed
set "SEED=1"
shift
goto parse

:opt_reset
set "SEED=1"
set "RESET=1"
shift
goto parse

:opt_dev
set "DEV=1"
shift
goto parse

:opt_nobrowser
set "OPENBROWSER=0"
shift
goto parse

:opt_port
if "%~2"=="" (
  echo [作业通] --port 后面要跟端口号，例如：start.bat --port 5050
  exit /b 2
)
set "PORT=%~2"
shift
shift
goto parse

:usage
echo 用法：start.bat [--seed] [--reset] [--port 5050] [--no-browser] [--dev]
exit /b 0

:run

rem ---------- 1. Python ----------
set "PYCMD="
py -3 -c "import sys; raise SystemExit(0 if sys.version_info>=(3,10) else 1)" >nul 2>&1 && set "PYCMD=py -3"
if not defined PYCMD (
  python -c "import sys; raise SystemExit(0 if sys.version_info>=(3,10) else 1)" >nul 2>&1 && set "PYCMD=python"
)
if not defined PYCMD (
  echo.
  echo [作业通] 没找到 Python 3.10 及以上版本。
  echo          请到 https://www.python.org/downloads/ 安装，安装时勾选 "Add python.exe to PATH"。
  echo.
  pause
  exit /b 1
)
echo [作业通] 使用 Python：%PYCMD%

rem ---------- 2. 虚拟环境 ----------
if not exist ".venv\Scripts\python.exe" (
  echo [作业通] 首次运行，创建虚拟环境 .venv ...
  %PYCMD% -m venv .venv
  if errorlevel 1 goto :fail
)
set "VPY=.venv\Scripts\python.exe"
if not exist "%VPY%" goto :fail

rem ---------- 3. 依赖 ----------
set "NEED_INSTALL=0"
if not exist ".venv\requirements.lock" set "NEED_INSTALL=1"
if exist ".venv\requirements.lock" (
  fc /b requirements.txt ".venv\requirements.lock" >nul 2>&1 || set "NEED_INSTALL=1"
)
if "%NEED_INSTALL%"=="1" (
  echo [作业通] 安装依赖（首次或 requirements.txt 有更新）...
  "%VPY%" -m pip install -q --disable-pip-version-check --upgrade pip >nul 2>&1
  "%VPY%" -m pip install -q --disable-pip-version-check -r requirements.txt
  if errorlevel 1 (
    echo [作业通] 依赖安装失败。可换国内镜像重试：
    echo         "%VPY%" -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
    pause
    exit /b 1
  )
  copy /y requirements.txt ".venv\requirements.lock" >nul
)

rem ---------- 4. 数据库 ----------
echo [作业通] 初始化数据库（幂等，已有数据不会丢）...
"%VPY%" -m flask --app wsgi:app init-db
if errorlevel 1 goto :fail

if "%SEED%"=="1" (
  if "%RESET%"=="1" (
    echo [作业通] 重建演示数据（会清空现有演示数据）...
    "%VPY%" -m flask --app wsgi:app seed-demo --reset
  ) else (
    echo [作业通] 写入演示数据（已存在则跳过）...
    "%VPY%" -m flask --app wsgi:app seed-demo
  )
  if errorlevel 1 goto :fail
)

rem ---------- 5. 启动 ----------
set "URL=http://127.0.0.1:%PORT%"
echo.
echo [作业通] 启动成功：%URL%
echo [作业通] 演示账号：管理员 admin / Admin@2026   教师 t001 / Teacher@2026   学生 202301001 / Student@2026
echo [作业通] 按 Ctrl + C 停止服务
echo.

if "%OPENBROWSER%"=="1" start "" "%URL%"

set "HOST=127.0.0.1"
set "PORT=%PORT%"
if "%DEV%"=="1" (
  "%VPY%" run.py
) else (
  "%VPY%" wsgi.py
)
goto :eof

:fail
echo.
echo [作业通] 启动失败，请查看上面的错误信息。
pause
exit /b 1
