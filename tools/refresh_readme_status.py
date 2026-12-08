"""刷新 README 生产状态表：按磁盘真实行数/mermaid 图数重算，并更新日期与合计行。

用法：在任意位置运行 python3 tools/refresh_readme_status.py（ROOT 相对脚本自身定位）
- 表格行允许 `-` 占位（F-08），会按实测值补齐；
- 合计行的章数不再写死，按实际章节数 len(stats) 生成。
"""
import datetime
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TODAY = datetime.date.today().isoformat()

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


# 数字格放宽为 [\d-]+：`| - | - |` 占位行也能被匹配并补齐
new_readme, nsub = re.subn(
    r"\| \[(\d{2}-.+?\.md)\]\(\1\) \| [\d-]+ \| [\d-]+ \| ✅([^|]*)\|", fix_table, readme
)

missing = sorted(set(stats) - {m.group(1) for m in re.finditer(
    r"^\| \[(\d{2}-.+?\.md)\]\(\1\) \| [\d-]+ \| [\d-]+ \| ✅", new_readme, re.M)})

total_lines = sum(l for l, _ in stats.values())
total_mmd = sum(m for _, m in stats.values())
# 合计行：章数按实际章节数生成，不写死 33/34
m2 = re.search(
    r"\*\*合计\*\*：\d+ 章（含 00 前置知识章）\+ 总览，共 \*\*[\d,]+(?:\+)? 行\*\*(?:（约 [\d,]+ 行）)?；全库 \*\*[\d,]+ 张 mermaid[^；]*；",
    new_readme,
)
if m2:
    new_readme = new_readme.replace(
        m2.group(0),
        f"**合计**：{len(stats)} 章（含 00 前置知识章）+ 总览，共 **{total_lines:,} 行**；全库 **{total_mmd} 张 mermaid 流程图/时序图/状态机图**；",
    )
else:
    print("警告：未匹配到「合计」行（模板可能已改版），合计未更新")

new_readme, ndate = re.subn(
    r"## 五、生产状态（\d{4}-\d{2}-\d{2}）", f"## 五、生产状态（{TODAY}）", new_readme
)

open(readme_path, "w", encoding="utf-8").write(new_readme)
print(
    f"README 表格替换 {nsub} 行 (共 {len(stats)} 章); 合计 {total_lines} 行 / {total_mmd} 图; "
    f"日期替换 {ndate} 处" + (f"; 缺行 {missing}" if missing else "")
)
