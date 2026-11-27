"""刷新 README 生产状态表：按磁盘真实行数/mermaid 图数重算，并更新日期与合计行。"""
import os
import re

ROOT = "/opt/data/workspace/java-interview-prep"

stats = {}
for f in sorted(os.listdir(ROOT)):
    if re.match(r"^\d{2}-", f) and f.endswith(".md"):
        text = open(os.path.join(ROOT, f), encoding="utf-8").read()
        stats[f] = (text.count("\n") + 1, len(re.findall(r"^```mermaid", text, re.M)))

readme_path = os.path.join(ROOT, "README.md")
readme = open(readme_path, encoding="utf-8").read()


def fix_table(m):
    fname, suffix = m.group(1), m.group(2).rstrip()
    if fname in stats:
        lines, mmd = stats[fname]
        return f"| [{fname}]({fname}) | {lines} | {mmd} | ✅{suffix} |"
    return m.group(0)


new_readme, nsub = re.subn(
    r"\| \[(\d{2}-.+?\.md)\]\(\1\) \| \d+ \| \d+ \| ✅([^|]*)\|", fix_table, readme
)

total_lines = sum(l for l, _ in stats.values())
total_mmd = sum(m for _, m in stats.values())
m2 = re.search(
    r"\*\*合计\*\*：33 章（含 00 前置知识章）\+ 总览，共 \*\*[\d,]+\+? 行\*\*(（约 [\d,]+ 行）)?；全库 \*\*[\d,]+ 张 mermaid[^；]*；",
    new_readme,
)
if m2:
    new_readme = new_readme.replace(
        m2.group(0),
        f"**合计**：33 章（含 00 前置知识章）+ 总览，共 **{total_lines:,} 行**；全库 **{total_mmd} 张 mermaid 流程图/时序图/状态机图**；",
    )

new_readme, ndate = re.subn(r"## 五、生产状态（\d{4}-\d{2}-\d{2}）", "## 五、生产状态（2026-11-27）", new_readme)

open(readme_path, "w", encoding="utf-8").write(new_readme)
print(f"README 表格替换 {nsub} 行; 合计 {total_lines} 行 / {total_mmd} 图")
