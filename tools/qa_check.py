"""全库质检（更新后终检）：
1) mermaid/代码围栏配平 2) 禁词扫描 3) 内部 .md 链接 4) 章内锚点(GitHub slug 算法，重复标题追加 -N)
5) 头尾导航一致性（章节必须恰好 2 条且相等） 6) 残留占位标记 7) 新增版本事实抽查
8) README 状态表与磁盘实测一致（禁止 `-` 占位） 9) 合并版 = 章节拼接 10) mermaid 中文标签/子图名加引号

用法：在任意位置运行 python3 tools/qa_check.py（ROOT 相对脚本自身定位）
"""
import importlib.util
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files = sorted(f for f in os.listdir(ROOT) if f.endswith(".md"))
check_files = [f for f in files if f[0].isdigit()] + ["README.md"]
MERGED = "合并版-全部章节.md"
CJK = re.compile(r"[一-鿿]")

# 磁盘实测：行数与 mermaid 图数（与 tools/refresh_readme_status.py 同口径）
chapter_stats = {}
for f in [x for x in files if x[0].isdigit()]:
    t = open(os.path.join(ROOT, f), encoding="utf-8").read()
    chapter_stats[f] = (t.count("\n") + 1, len(re.findall(r"^```mermaid", t, re.M)))


def slugify(h):
    h = h.strip().lower()
    h = re.sub(r"[`*_~]", "", h)
    h = re.sub(r"[^\w\s-]", "", h, flags=re.UNICODE)
    return h.replace(" ", "-")


def heading_slugs(text):
    """GitHub 风格锚点集合：重复标题按出现顺序追加 -1/-2，避免漏掉 `#xxx-1` 形式锚点。"""
    seen, out = {}, set()
    for m in re.finditer(r"^(#{1,6})\s+(.+)$", text, re.M):
        s = slugify(m.group(2))
        n = seen.get(s, 0)
        seen[s] = n + 1
        out.add(s if n == 0 else f"{s}-{n}")
    return out


def subgraph_name_quoted(arg):
    """子图名是否已加双引号：`subgraph "名称"`，或 `subgraph id["标题"]`（标题已引号）。"""
    arg = arg.strip()
    if arg.startswith('"'):
        return True
    m = re.search(r"[\[{]", arg)
    if m:
        if CJK.search(arg[:m.start()]):          # 括号之前的 id 含中文却未引号
            return False
        inner = re.match(r"[\[{]\s*([^\]}]*?)[\]}]", arg[m.start():])
        if not inner:
            return False
        title = inner.group(1).strip()
        return (not CJK.search(title)) or title.startswith('"')
    return not CJK.search(arg)                    # 纯文本子图名：含中文必须加引号


errors = []
for f in check_files:
    path = os.path.join(ROOT, f)
    text = open(path, encoding="utf-8").read()
    no_code = re.sub(r"```.*?```", "", text, flags=re.S)

    # 1) 围栏配平（全文含代码块）
    n = len(re.findall(r"^```", text, re.M))
    if n % 2:
        errors.append(f"{f}: 代码围栏不配平({n})")

    # 2) 禁词（不含合并版）
    for w in ["待核实", "TODO", "TL;DR"]:
        if w in no_code:
            lines = [i + 1 for i, l in enumerate(no_code.split("\n")) if w in l]
            errors.append(f"{f}: 禁词 {w} @lines {lines[:5]}")
    if "本书" in no_code:
        errors.append(f"{f}: 禁词 本书")

    # 3) 内部 .md 链接
    md_files = set(files)
    for m in re.finditer(r"\]\(([^)#\s]+?\.md)", no_code):
        target = m.group(1)
        if target.startswith(("http://", "https://", "mailto:")):
            continue  # 外链只判可达性，不在本脚本范围
        if target not in md_files:
            errors.append(f"{f}: 断链 {target}")

    # 4) 锚点（重复标题按 -N 计）
    heads = heading_slugs(no_code)
    for m in re.finditer(r"\]\(#([^)]+)\)", no_code):
        if m.group(1) not in heads:
            errors.append(f"{f}: 失效锚点 #{m.group(1)}")

    # 5) 头尾导航一致：章节必须恰好 2 条且完全相同
    navs = [l for l in text.split("\n") if "返回目录" in l]
    if f[0].isdigit():
        if len(navs) != 2:
            errors.append(f"{f}: 头尾导航 {len(navs)} 条（应为 2 条）")
        elif navs[0] != navs[-1]:
            errors.append(f"{f}: 头尾导航不一致")
    elif navs and navs[0] != navs[-1]:
        errors.append(f"{f}: 头尾导航不一致")

    # 6) 占位标记
    for pat in ["<!-- PART", "待填", "XXX占位"]:
        if pat in text:
            errors.append(f"{f}: 残留占位 {pat}")

    # 10) mermaid 中文节点标签 / 子图名必须加双引号
    for m in re.finditer(r"^```mermaid[^\n]*\n(.*?)^```", text, re.M | re.S):
        base = text[:m.start()].count("\n") + 2
        for j, line in enumerate(m.group(1).split("\n")):
            sm = re.match(r"^\s*subgraph\s+(.+)$", line)
            if sm and not subgraph_name_quoted(sm.group(1)):
                errors.append(f"{f}:{base + j}: mermaid 子图名未加引号 [{sm.group(1).strip()[:60]}]")
            for lab in re.findall(r"[\[{]\s*([^\]}]*?)\s*[\]}]", line):
                lab = lab.strip()
                if CJK.search(lab) and not lab.startswith('"'):
                    errors.append(f"{f}:{base + j}: mermaid 中文标签未加引号 [{lab[:60]}]")

# 7) 新增版本事实抽查（更新是否真的落盘）
must_have = [
    ("01-java-core.md", "2026-09-15 GA"),
    ("01-java-core.md", "JEP 523"),
    ("01-java-core.md", "JEP 534"),
    ("01-java-core.md", "JDK 28（2027-03）JEP 清单"),
    ("02-jvm.md", "JEP 534"),
    ("03-concurrency.md", "JEP 533"),
    ("05-mysql.md", "9.7 LTS"),
    ("05-mysql.md", "26.10.0"),
    ("06-redis.md", "8.12.2"),
    ("07-elasticsearch.md", "9.5.7"),
    ("08-kafka.md", "KIP-848"),
    ("08-kafka.md", "4.4.0"),
    ("09-rocketmq-rabbitmq.md", "5.5.1"),
    ("10-zookeeper.md", "3.10.0"),
    ("11-netty.md", "4.2.22.Final"),
    ("12-dubbo-nginx.md", "3.3.7"),
    ("12-dubbo-nginx.md", "HTTP/3"),
    ("14-spring-boot.md", "4.2.0 GA 2026-11-19"),
    ("14-spring-boot.md", "7.1.1"),
    ("14-spring-boot.md", "JSpecify"),
    ("14-spring-boot.md", "25.6.5.1"),
    ("15-spring-cloud-mybatis.md", "Oakwood"),
    ("15-spring-cloud-mybatis.md", "3.6.0"),
    ("15-spring-cloud-mybatis.md", "2026.0.0"),
    ("21-cloud-native-bigdata.md", "1.37"),
    ("27-event-driven-cqrs.md", "5.4.2"),
    ("31-ai-system-architecture.md", "2.1.0"),
    ("31-ai-system-architecture.md", "1.24.1"),
    ("32-emerging-trends.md", "LazyConstant"),
    ("32-emerging-trends.md", "2027-09"),
    ("32-emerging-trends.md", "2.2.0"),
    ("33-jvm-production-troubleshooting.md", "jdk.MethodTiming"),
    ("34-security-supply-chain.md", "PKCE"),
    ("34-security-supply-chain.md", "SBOM"),
    ("30-data-api-design.md", "LSM-tree"),
    ("22-engineering-practice.md", "契约测试"),
    ("32-emerging-trends.md", "迁移决策表"),
]
for f, kw in must_have:
    text = open(os.path.join(ROOT, f), encoding="utf-8").read()
    if kw not in text:
        errors.append(f"{f}: 缺少新增事实 [{kw}]")

# 8) README 生产状态表：每章一行、不得用 `-` 占位、每格必须等于磁盘实测值
readme = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
status_rows = {}
for m in re.finditer(
    r"^\| \[(\d{2}-.+?\.md)\]\(\1\) \| ([^|\n]+?) \| ([^|\n]+?) \| ✅", readme, re.M
):
    status_rows.setdefault(m.group(1), []).append(
        (m.group(2).strip(), m.group(3).strip())
    )
for f, (lines_n, mmd_n) in sorted(chapter_stats.items()):
    got = status_rows.get(f)
    if not got:
        errors.append(f"README.md: 状态表缺少 {f} 行")
        continue
    if len(got) > 1:
        errors.append(f"README.md: 状态表 {f} 出现 {len(got)} 行")
    for cell_l, cell_m in got:
        if cell_l == "-" or cell_m == "-":
            errors.append(f"README.md: {f} 状态表为 `-` 占位（应为 {lines_n} | {mmd_n}）")
            continue
        if not cell_l.isdigit() or not cell_m.isdigit():
            errors.append(f"README.md: {f} 状态表非数字 [{cell_l} | {cell_m}]")
            continue
        if int(cell_l) != lines_n or int(cell_m) != mmd_n:
            errors.append(
                f"README.md: {f} 状态表 {cell_l} | {cell_m} ≠ 实测 {lines_n} | {mmd_n}"
            )

# 9) 合并版必须等于章节拼接（复用 tools/merge.py 的生成逻辑）
try:
    spec = importlib.util.spec_from_file_location(
        "_merge_mod", os.path.join(ROOT, "tools", "merge.py")
    )
    merge_mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(merge_mod)

    parts = [
        "# Java 后端资深工程师 / 架构师面试复习宝典（合并版）\n\n",
        "> 本文件由 `tools/merge.py` 自动生成，请勿手改；内容更新后重跑脚本即可同步。\n",
        "> 单章阅读请回各章节文件；目录见 [README.md](README.md)。\n\n---\n",
    ]
    for name in merge_mod.chapter_files():
        body = open(os.path.join(ROOT, name), encoding="utf-8").read().rstrip() + "\n"
        parts.append(f"\n\n<!-- ===== 来源文件：{name} ===== -->\n\n")
        parts.append(body)
        parts.append("\n\n---\n")
    expected = "".join(parts).rstrip() + "\n"
    merged_path = os.path.join(ROOT, MERGED)
    if not os.path.exists(merged_path):
        errors.append(f"{MERGED}: 合并版缺失")
    else:
        actual = open(merged_path, encoding="utf-8").read()
        if actual != expected:
            errors.append(f"{MERGED}: 与章节拼接不一致（需重跑 python3 tools/merge.py）")
except Exception as e:  # noqa: BLE001
    errors.append(f"合并版校验失败: {e}")

print(f"检查 {len(check_files)} 个文件")
if errors:
    print(f"\n发现 {len(errors)} 个问题:")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("全部通过 ✅")
