"""把真实的 pytest 输出渲染成一张终端截图（用于 PPT 证据页，不手写数字）。"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "shots" / "09-pytest-terminal.png"
CMD = "PS> .\\.venv\\Scripts\\python -m pytest -q"
lines = (ROOT / "docs" / "shots" / "pytest-last-run.txt").read_text(encoding="utf-8").strip().splitlines()
lines = [ln for ln in lines if ln.strip()]
stat = [ln for ln in lines if "passed" in ln][-1]
dots = [ln for ln in lines if "[" in ln][:2]

W, H = 1200, 470
img = Image.new("RGB", (W, H), "#14213D")
d = ImageDraw.Draw(img)
d.rounded_rectangle([0, 0, W - 1, H - 1], radius=14, fill="#14213D", outline="#3454A8", width=2)
d.rectangle([0, 0, W, 46], fill="#1B2B4D")
for i, c in enumerate(["#E06C75", "#E5C07B", "#98C379"]):
    d.ellipse([20 + i * 26, 17, 32 + i * 26, 29], fill=c)

def _font(paths, size):
    for p in paths:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


MONO_PATHS = [
    "C:/Windows/Fonts/consola.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
]
CJK_PATHS = [
    "C:/Windows/Fonts/msyh.ttc",
    "C:/Windows/Fonts/simhei.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
]
mono = _font(MONO_PATHS, 21)
mono_b = _font(["C:/Windows/Fonts/consolab.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"], 21)
small = _font(MONO_PATHS, 16)
cjk = _font(CJK_PATHS, 18)

d.text((110, 14), "homeworkhub — pytest", font=small, fill="#8C97AA")
y = 78
d.text((28, y), CMD, font=mono, fill="#D7E2F5")
y += 44
for ln in dots:
    d.text((28, y), ln, font=mono, fill="#8C97AA")
    y += 38
y += 6
d.text((28, y), stat, font=mono_b, fill="#7FD1A0")
y += 46
# 中文说明使用系统 CJK 字体，避免 DejaVu 下变成方块。
d.text((28, y), "# 业务闭环 / 权限 / 存储 / 导入导出 / 部署配置，一次跑完", font=cjk, fill="#5B7FC7")

OUT.parent.mkdir(parents=True, exist_ok=True)
img.save(OUT)
print("saved", OUT, img.size)
