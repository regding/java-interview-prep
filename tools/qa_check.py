"""全库质检（更新后终检）：
1) mermaid/代码围栏配平 2) 禁词扫描 3) 内部 .md 链接 4) 章内锚点(GitHub slug 算法)
5) 头尾导航一致性 6) 残留占位标记 7) 新增版本事实抽查
"""
import os
import re
import sys

ROOT = "/opt/data/workspace/java-interview-prep"
files = sorted(f for f in os.listdir(ROOT) if f.endswith(".md"))
check_files = [f for f in files if f[0].isdigit()] + ["README.md"]


def slugify(h):
    h = h.strip().lower()
    h = re.sub(r"[`*_~]", "", h)
    h = re.sub(r"[^\w\s-]", "", h, flags=re.UNICODE)
    return h.replace(" ", "-")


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
        if m.group(1) not in md_files:
            errors.append(f"{f}: 断链 {m.group(1)}")

    # 4) 锚点
    heads = {slugify(m.group(2)) for m in re.finditer(r"^(#{1,6})\s+(.+)$", no_code, re.M)}
    for m in re.finditer(r"\]\(#([^)]+)\)", no_code):
        if m.group(1) not in heads:
            errors.append(f"{f}: 失效锚点 #{m.group(1)}")

    # 5) 头尾导航一致
    navs = [l for l in text.split("\n") if "返回目录" in l]
    if len(navs) >= 2 and navs[0] != navs[-1]:
        errors.append(f"{f}: 头尾导航不一致")

    # 6) 占位标记
    for pat in ["<!-- PART", "待填", "XXX占位"]:
        if pat in text:
            errors.append(f"{f}: 残留占位 {pat}")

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
    ("06-redis.md", "8.12.0"),
    ("07-elasticsearch.md", "9.5.7"),
    ("08-kafka.md", "KIP-848"),
    ("08-kafka.md", "4.4.0"),
    ("09-rocketmq-rabbitmq.md", "5.5.1"),
    ("10-zookeeper.md", "3.10.0"),
    ("11-netty.md", "4.2.21.Final"),
    ("12-dubbo-nginx.md", "3.3.7"),
    ("12-dubbo-nginx.md", "HTTP/3"),
    ("14-spring-boot.md", "4.2.0 GA 2026-11-25"),
    ("14-spring-boot.md", "7.1.0"),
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
]
for f, kw in must_have:
    text = open(os.path.join(ROOT, f), encoding="utf-8").read()
    if kw not in text:
        errors.append(f"{f}: 缺少新增事实 [{kw}]")

print(f"检查 {len(check_files)} 个文件")
if errors:
    print(f"\n发现 {len(errors)} 个问题:")
    for e in errors:
        print(" -", e)
    sys.exit(1)
print("全部通过 ✅")
