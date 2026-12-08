# java-interview-prep 版本更新差分（2026-11-27）

> 基于 2026-10-10 版本基线，逐项核实最新稳定版后生成。仅列有变化的条目。
> 核实通道：GitHub Releases（atom）、Maven Central maven-metadata.xml、nginx.org / dev.mysql.com / spring.io 官方页；endoflife.date 交叉验证。

---

## 1. 事实修正（库内断言已被上游打脸，优先看这里）

| 文件 | 旧断言 | 新事实 | 来源 |
|---|---|---|---|
| 10-zookeeper.md | **「不存在 3.10」** | **3.10.0 已 GA（2026-11-24，首个 3.10 线）** | GitHub Releases |
| 15-spring-cloud-mybatis.md | **「无 2026.x train」** | **2026.0.0 已 GA（2026-11）↔ Boot 4.2.0**（pom 确认） | Maven Central / spring-cloud-release |
| 01/32 章 | JEP 543「拟在 JDK 28 转正」、JEP 401「排入 28 预览」 | **JDK 28（2027-03）JEP 清单已定：543 转正、542 PEM 转正、401 Value Objects 首次预览**（另：Gen Shenandoah 535 默认、AOT 544、JSON 540 孵化等，32 章新增 28 行） | OpenJDK JEP 列表 |
| 15-spring-cloud-mybatis.md | MyBatis「3.5.19（2025-01），此后无新版本」 | **3.6.0 GA（2026-10-28，基线升至 Java 11；3.5 维护线止于 3.5.19/Java 8）** | GitHub Releases |

## 2. minor / 新 GA 版本

| 文件 | 旧值 | 新值 | 来源 |
|---|---|---|---|
| 14-spring-boot.md | Boot 当前 4.1.1 | **4.2.0 GA（2026-11-19）**，4.1 维护线 4.1.3；另注：Boot 4.2 起 Pulsar 支持弃用 | GitHub Releases |
| 14-spring-boot.md | Framework 7.0.9 | **7.1.0**（7.0 维护线 7.0.11） | GitHub Releases |
| 14-spring-boot.md | GraalVM 25.3.4.1 | **25.6.5.1（Innovation 6，2026-11-24，基线 JDK 25.0.5.1）** | GitHub Releases |
| 08-kafka.md | 最新 4.3.1 | **4.4.0（2026-10-13 GA）**：Share Groups 补齐死信队列（DLQ）、KIP-1170 统一集群元数据引导、Streams 拓扑描述插件 | GitHub Releases + 官方 release notes |
| 06-redis.md | 最新 8.10.2 | **8.12.0（2026-11-22 GA）**：压缩位图（redis-roaring 收编，`BITRANGEINTARRAY`）、大 zset B+ 树编码、**Set 成员级过期**（`SEXPIRE`/`STTL`，并写入 1.5 节 TTL 对比） | GitHub Releases |
| 07-elasticsearch.md | 当前 9.4.7 | **9.5.7**（9.5 线 2026-10 起；9.4 维护线 9.4.10） | GitHub Releases |
| 27-event-driven-cqrs.md | Axon v5.3.3 | **v5.4.2**（5.4.0 起 Axoniq Framework 仓库开源、saga/deadline 收敛为 axon-legacy） | GitHub Releases |
| 31/32 章 | Spring AI 2.0.1 | **2.1.0 GA（2026-11-20，2.0 维护线 2.0.3；支持 2026-07-28 现代 MCP 协议）** | Maven Central / GitHub Releases |
| 31/32 章 | LangChain4j 1.20 | **1.24.1（2026-11-26）**，1.19/1.11 维护线并行 | Maven Central / GitHub Releases |
| 32 章 | MCP Java SDK 2.0 | **2.2.0（2026-11-16）**：新增 2026-07-28 规范 stateless modern 协议（`io.modelcontextprotocol.modern`） | GitHub Releases |

## 3. patch 版本升级

| 文件 | 旧值 | 新值 | 来源 |
|---|---|---|---|
| 11-netty.md | 4.2.19.Final / 4.1.139.Final | **4.2.21.Final / 4.1.141.Final** | GitHub Releases |
| 12-dubbo-nginx.md | Dubbo 3.3.6（2025-10） | **3.3.7（2026-11-07）** | GitHub Releases |
| 12-dubbo-nginx.md | Nginx stable 1.30.5 / mainline 1.31.6 | **1.30.8 / 1.31.10** | nginx.org 官方下载页 |
| 05-mysql.md | 创新版示例止于 26.7 | 补充**创新版已到 26.10.0、9.7 LTS 补丁线 9.7.4**（均 2026-10-20） | dev.mysql.com + endoflife.date 交叉验证 |
| 21-cloud-native-bigdata.md | K8s 1.37 | 仍 1.37（补**补丁线 1.37.3；1.38 beta、预计 2026-12 GA**） | endoflife.date |

## 4. 工具与门面同步

- **tools/qa_check.py**：内置版本抽查词全部同步到本轮新值（旧抽查词还停在 8.10.1/9.4.6/3.9.5/4.2.17.Final/4.1.1 等上一轮值）——运行结果 35 个文件**全部通过**；恢复 02 章 JEP 534 抽查项，新增 27/32 章抽查项。
- **tools/refresh_readme_status.py**：状态生成日期 → 2026-11-27；README 状态表**补上缺失的 33 章行**并刷新（全库 17,958 行/146 图）；目录「Java 8~25」→「8~27」、32 章描述 →「Java 25~28 热点」。
- **合并版-全部章节.md**：重新生成（34 章 18,168 行）。

## 无变化确认（已核实仍为最新）

| 组件 | 库内值 | 核实结果 |
|---|---|---|
| RocketMQ | 5.5.1 | ✅ 仍为最新 |
| mybatis-spring-boot-starter | 3.0.5（Boot 3）/ 4.1.0（Boot 4） | ✅ 仍为最新 |
| Spring Cloud 2025.1 Oakwood | 线本身仍活跃 | ✅（补丁线 2025.1.3 → 2025.1.5） |
| JDK 27 GA 事实（G1 默认/紧凑对象头/JVMCI 移除） | 2026-09-15 | ✅ 无变化 |
| Kubernetes 1.37 | 2026-08-26 GA | ✅ 仍为最新 GA |

---

## 汇总

- **改动范围**：18 个文件（14 个章节文件 + README + 2 个工具脚本 + 合并版），+92/−78 行
- **变更性质**：① 4 处事实修正（旧断言被上游新版本证伪）；② 10 项 minor/GA 跟进；③ 5 项 patch 跟进；④ 工具抽查词与状态页同步
- **风险等级**：低～中。低：版本号文本替换；中：仅「JDK 28 JEP 清单」与「Spring Cloud 2026.0.0」两处是新事实写入（均有官方一手来源，见上表）
- **验证**：`tools/qa_check.py` 35 文件全部通过 ✅；全库残留旧值扫描为空 ✅
