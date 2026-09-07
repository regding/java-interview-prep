#!/usr/bin/env python3
"""重新生成「合并版-全部章节.md」。

用法：在仓库根目录运行 python3 tools/merge.py
- 按 00~33 编号顺序拼接所有章节（以文件名数字排序，README 不并入）；
- 每章之间插入分页标题与来源文件注释；
- 幂等：重复运行输出一致。
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "合并版-全部章节.md")

def chapter_files():
    files = []
    for name in os.listdir(ROOT):
        m = re.match(r"^(\d{2})-.+\.md$", name)
        if m:
            files.append((m.group(1), name))
    files.sort()
    return [name for _, name in files]

def main():
    parts = ["# Java 后端资深工程师 / 架构师面试复习宝典（合并版）\n\n",
             "> 本文件由 `tools/merge.py` 自动生成，请勿手改；内容更新后重跑脚本即可同步。\n",
             "> 单章阅读请回各章节文件；目录见 [README.md](README.md)。\n\n---\n"]
    for name in chapter_files():
        text = open(os.path.join(ROOT, name), encoding="utf-8").read().rstrip() + "\n"
        parts.append(f"\n\n<!-- ===== 来源文件：{name} ===== -->\n\n")
        parts.append(text)
        parts.append("\n\n---\n")
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("".join(parts).rstrip() + "\n")
    lines = sum(1 for _ in open(OUT, encoding="utf-8"))
    print(f"OK {os.path.basename(OUT)}: {len(chapter_files())} 章, {lines} 行")

if __name__ == "__main__":
    sys.exit(main())
