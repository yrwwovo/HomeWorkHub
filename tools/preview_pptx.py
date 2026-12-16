"""PPTX 预览渲染器（仅用于本项目自产的、结构简单的演示文稿自检）。

用 PIL 按形状坐标近似重绘：矩形/圆角/椭圆、文本框（含换行与对齐）、图片、表格。
目的不是像素级还原，而是在没有 PowerPoint/LibreOffice 的环境里检查：
文字是否溢出容器、元素是否重叠、图片比例是否失真、页面留白是否均衡。

用法：.venv/bin/python tools/preview_pptx.py docs/答辩PPT_xxx.pptx out_dir
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE, MSO_SHAPE_TYPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

SCALE = 120  # px / inch
EMU = 914400

REG = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
BOLD = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
_font_cache = {}


def font(size_pt, bold=False):
    key = (round(size_pt, 1), bold)
    if key not in _font_cache:
        px = max(8, int(size_pt * SCALE / 72))
        _font_cache[key] = ImageFont.truetype(BOLD if bold else REG, px)
    return _font_cache[key]


def color_of(fmt, default=None):
    try:
        if fmt.type is None:
            return default
        rgb = fmt.fore_color.rgb
        return "#" + str(rgb)
    except Exception:
        return default


def px(v):
    return int(round(v / EMU * SCALE))


def wrap(text, fnt, max_w, draw):
    """按像素宽度折行（中文逐字，英文按空格）。"""
    if not text:
        return [""]
    text = text.replace("\n", " ").replace("\x0b", " ").replace("\r", " ")
    lines, cur = [], ""
    for ch in text:
        trial = cur + ch
        if draw.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = ch
    lines.append(cur)
    return lines


def draw_text_block(draw, box, tf, register=None):
    x0, y0, x1, y1 = box
    max_w = max(8, x1 - x0)
    paragraphs = []
    for para in tf.paragraphs:
        runs = [(r.text, r.font.size.pt if r.font.size else 12,
                 bool(r.font.bold), color_of(r.font.color, "#14213D")) for r in para.runs]
        if not runs:
            continue
        size = max(r[1] for r in runs)
        bold = any(r[2] for r in runs)
        text = "".join(r[0] for r in runs)
        fnt = font(size, bold)
        lines = wrap(text, fnt, max_w, draw)
        paragraphs.append((lines, fnt, runs[0][3], para.line_spacing or 1.3, para.alignment))

    total_h = sum(len(l) * f.size * ls * 1.22 for l, f, _, ls, _ in paragraphs)
    anchor = tf.vertical_anchor
    y = y0
    if anchor == MSO_ANCHOR.MIDDLE:
        y = y0 + max(0, ((y1 - y0) - total_h) / 2)
    elif anchor == MSO_ANCHOR.BOTTOM:
        y = y1 - total_h

    for lines, fnt, color, ls, align in paragraphs:
        line_h = fnt.size * ls * 1.22
        for line in lines:
            w = draw.textlength(line, font=fnt)
            if align == PP_ALIGN.CENTER:
                tx = x0 + (max_w - w) / 2
            elif align == PP_ALIGN.RIGHT:
                tx = x1 - w
            else:
                tx = x0
            draw.text((tx, y), line, font=fnt, fill=color)
            y += line_h
    if register is not None:
        register.append((x0, y0, x1, y, tf.text[:24]))
    return y


def render(path, out_dir):
    prs = Presentation(path)
    W = px(prs.slide_width)
    H = px(prs.slide_height)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    warnings = []

    for idx, slide in enumerate(prs.slides, 1):
        img = Image.new("RGB", (W, H), "white")
        d = ImageDraw.Draw(img)
        boxes = []

        for shp in slide.shapes:
            try:
                x, y = px(shp.left), px(shp.top)
                w, h = px(shp.width), px(shp.height)
            except TypeError:
                continue

            if shp.shape_type == MSO_SHAPE_TYPE.PICTURE:
                try:
                    img.paste(Image.open(__import__("io").BytesIO(shp.image.blob)).convert("RGB"),
                              (x, y), )
                except Exception as exc:
                    warnings.append(f"P{idx} 图片失败: {exc}")
                boxes.append((x, y, x + w, y + h, "IMG"))
                continue

            if shp.has_table:
                tbl = shp.table
                cy = y
                for r in range(len(tbl.rows)):
                    rh = px(tbl.rows[r].height)
                    cx = x
                    for c in range(len(tbl.columns)):
                        cw = px(tbl.columns[c].width)
                        cell = tbl.cell(r, c)
                        fill = color_of(cell.fill, "#FFFFFF")
                        d.rectangle([cx, cy, cx + cw, cy + rh], fill=fill)
                        cell_tf = cell.text_frame
                        inner = (cx + 12, cy + 6, cx + cw - 8, cy + rh - 4)
                        used = draw_text_block(d, inner, cell_tf)
                        if used > cy + rh + 2:
                            warnings.append(f"P{idx} 表格文字超出单元格：{cell_tf.text[:20]}")
                        cx += cw
                    cy += rh
                continue

            if shp.shape_type == MSO_SHAPE_TYPE.GROUP:
                continue
            fill = color_of(shp.fill) if hasattr(shp, "fill") else None
            outline = color_of(shp.line) if hasattr(shp, "line") else None
            kind = shp.shape_type
            radius = 0
            if shp.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE:
                try:
                    if shp.auto_shape_type == MSO_SHAPE.ROUNDED_RECTANGLE:
                        radius = int(min(w, h) * (shp.adjustments[0] if len(shp.adjustments) else 0.1))
                    if shp.auto_shape_type == MSO_SHAPE.OVAL:
                        d.ellipse([x, y, x + w, y + h], fill=fill, outline=outline)
                        fill = None
                except Exception:
                    pass
            if fill or outline:
                if radius:
                    d.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=fill,
                                        outline=outline, width=2 if outline else 0)
                else:
                    d.rectangle([x, y, x + w, y + h], fill=fill, outline=outline,
                                width=2 if outline else 0)

            if shp.has_text_frame and shp.text_frame.text.strip():
                ml = px(shp.text_frame.margin_left)
                mr = px(shp.text_frame.margin_right)
                mt = px(shp.text_frame.margin_top)
                mb = px(shp.text_frame.margin_bottom)
                used = draw_text_block(d, (x + ml, y + mt, x + w - mr, y + h - mb), shp.text_frame, boxes)
                if used > y + h + 6:
                    warnings.append(f"P{idx} 文本溢出 {used - (y + h)}px：{shp.text_frame.text[:24]}")

        # 压字检测：两个文本块的实际绘制区域重叠过多时提示
        for i in range(len(boxes)):
            ax0, ay0, ax1, ay1, at = boxes[i]
            for j in range(i + 1, len(boxes)):
                bx0, by0, bx1, by1, bt = boxes[j]
                ox = min(ax1, bx1) - max(ax0, bx0)
                oy = min(ay1, by1) - max(ay0, by0)
                if ox > 4 and oy > 4:
                    area = ox * oy
                    small = min((ax1 - ax0) * (ay1 - ay0), (bx1 - bx0) * (by1 - by0))
                    if small > 0 and area / small > 0.18:
                        warnings.append(f"P{idx} 疑似压字：「{at}」×「{bt}」重叠 {area / small:.0%}")

        img.save(out / f"slide{idx:02d}.png")

    print(f"渲染完成：{len(prs.slides)} 页 → {out}")
    if warnings:
        print("提醒：")
        for w in warnings:
            print(" -", w)


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else "preview")
