# 更新日志（CHANGELOG）

本文件按时间倒序记录本库的实质性更新：版本事实核实、硬错误修正与结构调整。
2026-10、2026-11 两轮的逐项差分明细保留在 [UPDATE-DIFF-2026-10.md](UPDATE-DIFF-2026-10.md) 与 [UPDATE-DIFF-2026-11.md](UPDATE-DIFF-2026-11.md)（历史 diff 明细，其中的版本号为当时值，引用现行版本请以各章章首「主讲版本」与版本注记为准）。

---

## 2026-12-21 · P3 缺口拓展

- 新增 [34 章 · 应用安全与供应链](34-security-supply-chain.md)：Spring Security 7 过滤器链、OAuth2/OIDC 授权码 + PKCE 与 JWT 校验、SSRF/反序列化/文件上传/XXE、密钥管理（Vault/KMS/轮换/信封加密）、依赖供应链（SBOM/SLSA/cosign 签名/漏洞扫描门禁）、越权/注入/XSS/CSRF 与威胁建模、安全上线清单；全库增至 35 章（00–34）。
- [30 章](30-data-api-design.md) 新增 §9 PostgreSQL 与 LSM 存储：PG 多版本元组 + vacuum 与 InnoDB undo 对比、WAL、B-tree/GIN/GiST/BRIN 索引、分区与 MySQL 选型边界；LSM-tree 原理与三放大、RocksDB/Cassandra/ClickHouse 定位。
- [22 章](22-engineering-practice.md) §3 新增测试工程进阶：Testcontainers 工程化、契约测试（Pact）、性能回归、故障注入/混沌、测试数据治理、灰度与回滚 checklist。
- [32 章](32-emerging-trends.md) 新增 §7 迁移决策表：JDK 17→21→25 与 Boot 3→4 每步关键变化、风险点与三层验证手段。
- [25 章](25-interview-question-bank.md) §14 新增安全类题目索引（14.4）指向 34 章；README 目录/路线图/状态表同步 35 章。

## 2026-12-21 · P2 去重收敛

- [33 章](33-jvm-production-troubleshooting.md) 瘦身为面试答题框架版（487→248 行）：删除与姊妹库 handbook 01 章近原文复制的工具箱全量内容，保留四步法答题结构、OOM 7 种分流决策表、泄漏模式速答、CPU 四步定位与追问应对，每节末链接 handbook 对应章；章首声明生产事实以 handbook 为唯一权威源。
- [02 章](02-jvm.md) §5 故障排查瘦身为原理级概述 + 链接 33 章与 handbook，删除与 handbook 重复的操作细节。
- canonical chapter 标注：分布式锁原理以 [16 章](16-distributed-basics.md) 为准（[06 章](06-redis.md) 只讲 Redis 实现）；虚拟线程以 [03 章](03-concurrency.md) §9 为准（01/14/21/32 章加指向）；幂等以 16 章 §7 为准、限流以 [17 章](17-high-concurrency.md) §4 为准。
- 历史八股压缩为演进对照表：[04 章](04-collections-src.md) HashMap 1.7 死循环与 CHM Segment 分段锁、[02 章](02-jvm.md) CMS、[03 章](03-concurrency.md) 偏向锁（保留结论句与淘汰原因，删冗长推导与状态机图）。

## 2026-12-21 · P1 溯源基础设施

- 每章（00–33）章首统一加「主讲版本 + 核实日期」基线声明，章末统一加「来源与版本」小节（官方文档链接 + 断言类别说明：官方事实/源码推导/生产经验/面试常见说法）。
- 全库「最新/当前版本」裸断言改为「截至 2026-12」式表述（章首注记与正文版本断言抽查）。
- 新建本 CHANGELOG；README 增加姊妹库、许可证、勘误入口三节，「生产状态」改名「更新状态」，面试题数量改为可复现口径。
- 许可证改为双许可：文档 CC BY 4.0 + `tools/` 脚本 MIT（见 [LICENSE](LICENSE)）。
- [25 章](25-interview-question-bank.md) 章首增加口径说明（题型汇编、非逐题出处核实、薪资职级为量级参考）。

## 2026-12-21 · P0 硬错误修正

深度 review 后的一轮纠错，涉及 [01](01-java-core.md)、[02](02-jvm.md)、[03](03-concurrency.md)、[04](04-collections-src.md)、[05](05-mysql.md)、[06](06-redis.md)、[13](13-spring-core.md)、[14](14-spring-boot.md)、[15](15-spring-cloud-mybatis.md)、[16](16-distributed-basics.md)、[25](25-interview-question-bank.md)、[33](33-jvm-production-troubleshooting.md) 章与 README、质检脚本。主要修正包括：

- Spring 三级缓存提前代理同一性、CGLIB 代理与目标 Bean 的构造器区别、Boot 3.x 中 `spring.factories` 的实际存续范围；
- MySQL Next-Key Lock 区间方向、RC 下间隙锁的例外场景；
- 分布式多数派公式与 CAP 分类口径；
- Redis `WAIT` 语义；JVM 栈上分配/PermGen/CMS 默认阈值等八股误述；
- OOM 分类口径与姊妹库 [java-troubleshooting-handbook](https://github.com/regding/java-troubleshooting-handbook) 对齐（7 种标准短语，signal 类崩溃单列）；
- 补丁级版本跟进：Redis 8.12.2、Spring Boot 4.2.1 / Framework 7.1.1。

## 2026-12-08 · 全库 review 修正

- 版本事实 + 硬错误 + 结构一致性的一轮全库修正（提交 `a17205f`）。
- 版本面跟进到 2026-12 初：Redis 8.12、Elasticsearch 9.6.0、Netty 4.2.22.Final 等（以各章版本注记为准）。

## 2026-11-27 · 版本事实核实与更新（18 文件）

逐项差分明细见 [UPDATE-DIFF-2026-11.md](UPDATE-DIFF-2026-11.md)。要点：

- 事实修正：ZooKeeper 3.10.0 已 GA（[10 章](10-zookeeper.md) 旧断言「不存在 3.10」被上游打脸）；Spring Cloud 2026.0.0 已 GA 对应 Boot 4.2.0（[15 章](15-spring-cloud-mybatis.md)）；MyBatis 3.6.0 GA、基线升至 Java 11；JDK 28 JEP 清单确定（[01](01-java-core.md)/[32](32-emerging-trends.md) 章）。
- 新 GA：Spring Boot 4.2.0 / Framework 7.1.0（[14 章](14-spring-boot.md)）；Kafka 4.4.0（[08 章](08-kafka.md)）；Redis 8.12.0 压缩位图与 Set 成员级过期（[06 章](06-redis.md)）；Elasticsearch 9.5 线（[07 章](07-elasticsearch.md)）；Axon 5.4.2（[27 章](27-event-driven-cqrs.md)）；Spring AI 2.1.0、LangChain4j 1.24.1、MCP Java SDK 2.2.0（[31](31-ai-system-architecture.md)/[32](32-emerging-trends.md) 章）。
- patch 跟进：Netty、Dubbo 3.3.7、Nginx、MySQL 26.10.0 / 9.7.4、K8s 1.37.3。
- 工具与门面：`tools/qa_check.py` 抽查词同步、README 状态表补齐 33 章行、合并版重新生成。

## 2026-10-10 · 版本更新

逐项差分明细见 [UPDATE-DIFF-2026-10.md](UPDATE-DIFF-2026-10.md)。要点（均为当时值）：

- Redis 8.10.2（[06 章](06-redis.md)）、Elasticsearch 9.4.7（[07 章](07-elasticsearch.md)）、Netty 4.2.19.Final（[11 章](11-netty.md)）、ZooKeeper 3.9.6/3.8.7（[10 章](10-zookeeper.md)）、Axon 5.3.3（[27 章](27-event-driven-cqrs.md)）、Nginx 1.30.5/1.31.6（[12 章](12-dubbo-nginx.md)）、Spring Framework 7.0.9。

## 更早

- 2026-09-18：JDK 27 GA 事实更新 + JDK 28 展望。
- 2026-09-07：更新至 2026-09 版本事实（JDK 26/27、Boot 4.1 + Framework 7 生态、K8s 1.37 等）；新增 `tools/` 合并与质检脚本。
- 2026-08-27：初始版本。
