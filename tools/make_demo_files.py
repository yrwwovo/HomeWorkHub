"""生成答辩演示用的示例文件（可重复运行）。

产物在 demo_files/：
- 学生名单_演示.xlsx  导入演示（8 个假学生）
- 示例作业_报告.pdf   正常提交演示（合法 PDF，可打开）
- 示例作业_代码.zip   多文件/压缩包提交演示
- 错误文件.exe        扩展名拒绝演示（内容为占位文本）
- README.md           使用说明
"""
from __future__ import annotations

import io
import zipfile
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "demo_files"


def make_pdf(path: Path, title: str, lines: list[str]) -> None:
    """生成带正确 xref 的最小 PDF（Helvetica，中文用 Latin-1 近似）。"""
    def esc(text: str) -> str:
        return text.replace("\\", r"\\").replace("(", r"\(").replace(")", r"\)")

    content_parts = ["BT", "/F1 20 Tf", "72 780 Td", f"({esc(title)}) Tj", "/F1 11 Tf", "0 -28 Td"]
    for line in lines:
        content_parts.append(f"({esc(line)}) Tj")
        content_parts.append("0 -18 Td")
    content_parts.append("ET")
    stream = "\n".join(content_parts).encode("latin-1", "replace")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(out.tell())
        out.write(f"{number} 0 obj\n".encode() + body + b"\nendobj\n")
    xref_at = out.tell()
    out.write(f"xref\n0 {len(objects) + 1}\n".encode())
    out.write(b"0000000000 65535 f \n")
    for offset in offsets:
        out.write(f"{offset:010d} 00000 n \n".encode())
    out.write(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_at}\n%%EOF\n".encode()
    )
    path.write_bytes(out.getvalue())


def make_students_xlsx(path: Path) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "学生名单"
    headers = ["学号", "姓名"]
    ws.append(headers)
    names = ["测试甲", "测试乙", "测试丙", "测试丁", "测试戊", "测试己", "测试庚", "测试辛"]
    for index, name in enumerate(names, start=1):
        ws.append([f"20239000{index}", name])
    header_fill = PatternFill("solid", fgColor="1F4E79")
    for cell in ws[1]:
        cell.font = Font(color="FFFFFF", bold=True)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 14
    ws.freeze_panes = "A2"
    wb.save(path)


def make_zip(path: Path) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(
            "README.txt",
            "演示压缩包。\n包含 black_scholes.py 与 tests.py，用于演示多文件提交与自动命名。\n",
        )
        archive.writestr(
            "black_scholes.py",
            "def call_price(s, k, r, sigma, t):\n"
            "    from math import log, sqrt, exp\n"
            "    from statistics import NormalDist\n"
            "    d1 = (log(s / k) + (r + sigma ** 2 / 2) * t) / (sigma * sqrt(t))\n"
            "    d2 = d1 - sigma * sqrt(t)\n"
            "    return s * NormalDist().cdf(d1) - k * exp(-r * t) * NormalDist().cdf(d2)\n",
        )
        archive.writestr(
            "tests.py",
            "from black_scholes import call_price\n"
            "assert abs(call_price(100, 100, 0.05, 0.2, 1) - 10.45) < 0.2\n"
            "print('ok')\n",
        )


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    make_students_xlsx(OUT / "学生名单_演示.xlsx")
    make_pdf(
        OUT / "示例作业_报告.pdf",
        "Black-Scholes Option Pricing",
        [
            "Course: Financial Engineering 2301",
            "Student: demo student",
            "",
            "1. Model assumptions and derivation",
            "2. Calibration with market data",
            "3. Sensitivity analysis (delta, gamma, vega)",
            "",
            "This file is generated for the HomeworkHub demonstration.",
        ],
    )
    make_zip(OUT / "示例作业_代码.zip")
    (OUT / "错误文件.exe").write_bytes(b"MZ\x90\x00 fake executable for extension validation demo\n")
    print(f"demo files written to {OUT}")


if __name__ == "__main__":
    main()
