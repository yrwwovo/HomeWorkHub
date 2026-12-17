"""一次性修订：答辩 PPT 第 7/13 页边界表述（去掉学校服务器部署承诺）。"""
from pathlib import Path

from pptx import Presentation

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "docs" / "答辩PPT_作业通HomeworkHub_正式版.pptx"

REPLACEMENTS = {
    "学校服务器不会为你装环境": "运行环境不会预装所有依赖",
    "同一套代码在 Linux 与 Windows 都能一键启动；生产脚本在密钥、可信代理、HTTPS 缺失时拒绝启动。":
        "同一套代码在 Linux 与 Windows 提供启动脚本；配置缺失时给出明确提示并拒绝启动。",
    "有真实课程数据、确认批阅口径后再做": "有明确批阅需求并确认口径后再做",
    "学校提供 SMTP 与通知渠道后再接": "具备邮件服务与通知渠道后再接",
    "所有验证都在本机完成，没有做过整班百人同时提交的压力测试。":
        "系统仅在本机环境完成验证，尚未在真实教学环境中试用；未做整班百人同时提交的压力测试。",
    "下一步：把“安装到学校服务器”这条路走完，再用一个真实班级跑一轮。":
        "下一步：用真实课程数据在本机完成一轮试用，再评估后续扩展条件。",
}


def main():
    prs = Presentation(str(TARGET))
    changed = []
    for idx, slide in enumerate(prs.slides, start=1):
        for shp in slide.shapes:
            if not shp.has_text_frame:
                continue
            for para in shp.text_frame.paragraphs:
                for run in para.runs:
                    for old, new in REPLACEMENTS.items():
                        if old in run.text:
                            run.text = run.text.replace(old, new)
                            changed.append((idx, old[:24]))
    prs.save(str(TARGET))
    for item in changed:
        print("P%d <- %s" % item)
    print("total replaced:", len(changed))


if __name__ == "__main__":
    main()
