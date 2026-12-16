#!/usr/bin/env bash
# =============================================================
# 作业通 HomeworkHub · Linux / macOS 一键启动
#
#   ./start.sh                首次自动建虚拟环境、装依赖、建库，然后启动
#   ./start.sh --seed         首次启动并写入演示数据（教师/学生/作业）
#   ./start.sh --reset        清空并重建演示数据（演示前用）
#   ./start.sh --port 5050    换端口
#   ./start.sh --host 0.0.0.0 允许同网段其它设备访问（教室投屏/手机演示）
#   ./start.sh --no-browser   不自动打开浏览器
#   ./start.sh --dev          开发模式（自动重载，改代码即时生效）
#
# 停止：Ctrl + C
# =============================================================
set -euo pipefail

cd "$(dirname "$0")"
ROOT="$(pwd)"

PORT="${PORT:-5000}"
HOST="${HOST:-127.0.0.1}"
SEED=0
RESET=0
DEV=0
OPEN_BROWSER=1

while [ $# -gt 0 ]; do
  case "$1" in
    --seed)       SEED=1 ;;
    --reset)      SEED=1; RESET=1 ;;
    --dev)        DEV=1 ;;
    --no-browser) OPEN_BROWSER=0 ;;
    --port)       PORT="${2:?--port 需要一个端口号}"; shift ;;
    --host)       HOST="${2:?--host 需要一个地址}"; shift ;;
    -h|--help)    sed -n '2,17p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "[启动] 未知参数：$1（--help 查看用法）"; exit 2 ;;
  esac
  shift
done

say() { printf '\033[1;34m[作业通]\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m[作业通]\033[0m %s\n' "$*" >&2; exit 1; }

# ---------- 1. Python ----------
PY=""
for candidate in python3.12 python3.11 python3.10 python3 python; do
  if command -v "$candidate" >/dev/null 2>&1; then
    if "$candidate" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
      PY="$candidate"; break
    fi
  fi
done
[ -n "$PY" ] || die "没找到 Python 3.10 及以上版本。请先安装：Debian/Ubuntu 用 sudo apt install python3 python3-venv，macOS 用 brew install python。"
say "Python：$($PY -V 2>&1)（$PY）"

# ---------- 2. 虚拟环境 ----------
if [ ! -x ".venv/bin/python" ]; then
  say "首次运行，创建虚拟环境 .venv ..."
  "$PY" -m venv .venv || die "创建虚拟环境失败。Debian/Ubuntu 需要先装 python3-venv。"
fi
VPY=".venv/bin/python"
[ -x "$VPY" ] || die "虚拟环境不可用：$ROOT/.venv/bin/python"

# ---------- 3. 依赖 ----------
STAMP=".venv/.requirements.sha256"
WANT="$(if command -v sha256sum >/dev/null 2>&1; then sha256sum requirements.txt | cut -d' ' -f1; else shasum -a 256 requirements.txt | cut -d' ' -f1; fi)"

install_deps() {
  # 优先 pip；虚拟环境若由 uv 创建（无 pip）则回退到 uv，再回退到 ensurepip
  if "$VPY" -m pip --version >/dev/null 2>&1; then
    "$VPY" -m pip install -q --disable-pip-version-check --upgrade pip >/dev/null 2>&1 || true
    "$VPY" -m pip install -q --disable-pip-version-check -r requirements.txt
    return $?
  fi
  if command -v uv >/dev/null 2>&1; then
    uv pip install --python "$VPY" -q -r requirements.txt
    return $?
  fi
  "$VPY" -m ensurepip --upgrade >/dev/null 2>&1 || true
  if "$VPY" -m pip --version >/dev/null 2>&1; then
    "$VPY" -m pip install -q --disable-pip-version-check -r requirements.txt
    return $?
  fi
  return 1
}

if [ ! -f "$STAMP" ] || [ "$(cat "$STAMP")" != "$WANT" ]; then
  say "安装依赖（首次或 requirements.txt 有更新）..."
  if ! install_deps; then
    die "依赖安装失败。请检查网络，或换用国内镜像重试：
  $VPY -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple"
  fi
  printf '%s' "$WANT" > "$STAMP"
fi

# ---------- 4. 数据库 ----------
say "初始化数据库（幂等，已有数据不会丢）..."
"$VPY" -m flask --app wsgi:app init-db >/dev/null || die "数据库初始化失败。"

if [ "$SEED" = "1" ]; then
  if [ "$RESET" = "1" ]; then
    say "重建演示数据（会清空现有演示数据）..."
    "$VPY" -m flask --app wsgi:app seed-demo --reset >/dev/null || die "写入演示数据失败。"
  else
    say "写入演示数据（已存在则跳过）..."
    "$VPY" -m flask --app wsgi:app seed-demo >/dev/null || die "写入演示数据失败。"
  fi
fi

# ---------- 5. 启动 ----------
URL="http://127.0.0.1:${PORT}"
if [ "$HOST" != "127.0.0.1" ]; then
  LAN_IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
  [ -n "${LAN_IP:-}" ] || LAN_IP="<本机内网IP>"
  URL="http://${LAN_IP}:${PORT}"
fi

echo
say "启动成功：$URL"
say "演示账号：管理员 admin / Admin@2026　教师 t001 / Teacher@2026　学生 202301001 / Student@2026"
say "按 Ctrl + C 停止服务"
echo

if [ "$OPEN_BROWSER" = "1" ]; then
  ( sleep 2
    if command -v xdg-open >/dev/null 2>&1 && [ -n "${DISPLAY:-}" ]; then xdg-open "$URL" >/dev/null 2>&1
    elif command -v open >/dev/null 2>&1; then open "$URL" >/dev/null 2>&1
    fi ) &
fi

export HOST PORT
if [ "$DEV" = "1" ]; then
  # 开发模式：Flask 自带重载，改模板/代码即时生效
  exec "$VPY" run.py
else
  # 演示/试用模式：waitress 多线程，接近真实部署
  exec "$VPY" wsgi.py
fi
