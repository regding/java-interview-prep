
[⬅️ 上一章](31-ai-system-architecture.md) · [📖 返回目录](README.md) · [➡️ 下一章](33-jvm-production-troubleshooting.md)
# 32 · 2025-2026 新兴面试热点（资深向）

> 主讲版本：新兴热点（截至 2026-12：JDK 25 LTS / 27 GA、Spring Boot 4.2、Spring AI 2.1、MCP Java SDK 2.2）；核实日期：2026-12-21

> 适用对象：10+ 年经验的资深工程师 / 架构师候选人。本章不堆新名词，而是把近一两年面试里**反复出现、但传统八股覆盖不到**的五个热点讲透：① 虚拟线程的生产实践（不只是"会写"，而是"敢上生产"）；② AI 编码助手如何真正进入工程工作流；③ 可观测性新趋势（OpenTelemetry / eBPF / 持续剖析）；④ Java + AI 的集成范式与 MCP 协议；⑤ Java 25 LTS 的面试要点。落点：能结合自己项目讲出"踩过什么坑、怎么决策"，而不是复述文档。
> 🧭 初学者前置：03 章 §9 虚拟线程 + 29 章可观测性。

**📌 本章速览：核心要点**

1. **虚拟线程不是银弹**：JDK 24（JEP 491）修复了 `synchronized` 导致的 pinning——**24+ 在 `synchronized` 方法/块内阻塞不再 pin 载体线程**，现在仍会 pin 的是 **native 方法 / JNI / FFM 调用期间**；但收益仍 **IO 密集型才显著**，**CPU 密集型**只是不 pin 而已、省不掉算力，**长锁**虽不 pin 却会长时间占住锁与吞吐，照样要优化；迁移套路是"先把线程池换成 `Executors.newVirtualThreadPerTaskExecutor()`，再用 JFR 看 `jdk.VirtualThreadPinned` 事件收尾"，而不是直接全量替换；
2. **AI 编码助手是"结对程序员"不是"代写"**：资深用法是让它做样板生成、测试补全、代码审查、重构建议，关键决策与架构仍由人把控；面试要能讲清"我怎么 review AI 生成的代码、怎么防止它引入隐性 bug"；
3. **可观测性正在从"埋点 + 日志"走向"标准协议 + 内核态 + 持续剖析"**：OpenTelemetry 已成事实标准（trace/metric/log 统一）；eBPF 让无侵入的内核级观测成为可能；持续剖析（Continuous Profiling）把"上线后才发现慢"变成"实时火焰图"；
4. **Java + AI 的工程范式是"门面 + 工具调用 + RAG"**，MCP（Model Context Protocol）把"模型连工具"标准化（2024-11 初版、2025-06 修订），让 Agent 复用同一套工具协议，避免每个模型各写一套适配器；**Spring AI 已到 2.1.0（2026-11 GA，Boot 4 世代；1.1.x 对应 Boot 3.5）**，MCP Java SDK 当前 2.2.0（2026-06 GA 2.0，Streamable HTTP 优先、SSE 弃用；**2.2 新增 2026-07-28 规范的 stateless modern 协议**：重做 Streamable HTTP、彻底去会话，位于 `io.modelcontextprotocol.modern`）；
5. **Java 25（2025-09 LTS）面试要点**：ScopedValue 转正（JEP 506）、Compact Object Headers 转正（JEP 519，降内存开销）、Generational Shenandoah 转正（JEP 521）、**Compact Source Files 转正（JEP 512）**、结构化并发仍**第五次预览**（JEP 505，未转正）——能讲清"哪个转正、哪个还在预览"才是版本体感；**JDK 26（2026-03）/27（2026-09 GA）要点**：26 = HttpClient HTTP/3（JEP 517）+ AOT 对象缓存任意 GC（JEP 516）+ Applet 移除（JEP 504）；27 = **G1 全环境默认 GC（JEP 523）**+ **紧凑对象头默认开启（JEP 534）**+ TLS 后量子混合密钥交换（JEP 527）+ JVMCI 整体移除（JDK-8382582）+ `-noverify`/`-Xverify:none` 移除（JDK-8373481）；结构化并发 JEP 543 已列入 **JDK 28 清单转正**；Valhalla 值类型 **JEP 401 已合入 mainline（2026-07-31），列入 JDK 28 预览**；下一个 LTS 是 29（2027-09）。

---

### 📑 本章目录

- [1. 虚拟线程的生产实践](#1-虚拟线程的生产实践)
- [2. AI 编码助手与工程工作流](#2-ai-编码助手与工程工作流)
- [3. 可观测性新趋势：OTel / eBPF / 持续剖析](#3-可观测性新趋势otel--ebpf--持续剖析)
- [4. Java + AI 集成与 MCP 协议](#4-java--ai-集成与-mcp-协议)
- [5. Java 25 LTS 面试要点（+ 26/27 增量）](#5-java-25-lts-面试要点-2627-增量)
- [6. 初学者怎么用本章（新手视角的热点导航）](#6-初学者怎么用本章新手视角的热点导航)
- [7. 迁移决策表：JDK 17→21→25 与 Boot 3→4](#7-迁移决策表jdk-172125-与-boot-34)
- [考点速查表](#考点速查表)

---

## 1. 虚拟线程的生产实践

> 📌 **canonical 标注**：虚拟线程原理与 pinning 以 [03 章 §9](03-concurrency.md) 为准，本节只讲生产迁移实践与决策。

### 1.1 什么时候该上、什么时候别上

- **收益场景**：IO 密集型、并发连接多但每个请求阻塞时间短（Web 服务、RPC 网关、消息消费）。虚拟线程让"一个请求一个线程"的写法在百万级并发下依然廉价（载体线程只是平台线程，数量≈CPU 核数）。
- **无效甚至有害场景**：
  - **CPU 密集型**：虚拟线程不增加算力，反而因调度增加开销；
  - **`synchronized` 内长时间阻塞**：JDK 24 前会 **pinning**（载体线程被钉死，虚拟线程无法卸载，退化为平台线程阻塞）；**JDK 24（JEP 491）起 `synchronized` 内的阻塞已不再 pin**——现在仍会 pin 的只剩 **native 方法 / JNI / FFM 调用期间**；但长锁虽不 pin，仍会长时间占住锁与吞吐，依然应换 `ReentrantLock`（可超时、可中断）；
  - **大量 `ThreadLocal` 滥用**：虚拟线程数量巨大，ThreadLocal 内存放大明显，应改用 **ScopedValue**（见 §5）。

### 1.2 迁移套路（面试能讲清步骤）

```
旧：ExecutorService pool = Executors.newFixedThreadPool(200);
新：ExecutorService pool = Executors.newVirtualThreadPerTaskExecutor();  // JDK 21+
```
1. **先换执行器**：把业务线程池替换成 `newVirtualThreadPerTaskExecutor()`，代码改动极小；
2. **用 JFR 验证**：开启 JFR，关注 `jdk.VirtualThreadPinned` 事件（pinning 次数与时长），找出仍会 pin 的代码路径；
3. **把 `synchronized` 改 `ReentrantLock`**（JDK 24 前必要；24+ 后 `synchronized` 已不 pin，但长阻塞仍建议换锁以便超时）；
4. **移除无谓 ThreadLocal**：换 ScopedValue 或显式传参；
5. **压测对比**：关注吞吐、P99 延迟、载体线程数（应远小于虚拟线程数）。

### 1.3 面试高频题

**Q1：虚拟线程是不是越多越好？会不会 OOM？**
解答：虚拟线程本身内存开销极小（栈初始几 KB，按需增长），但**每个虚拟线程仍持有一个任务的对象图 + 可能的 ThreadLocal**，数量无节制仍会吃内存；更要警惕「虚拟线程里套长阻塞」——native/JNI/FFM 调用会 **pin** 载体线程（`synchronized` 长阻塞自 JDK 24 起已不 pin，但仍会长时间占住锁），载体被打满后表现像"线程池打满"而不是"虚拟线程廉价"。结论：虚拟线程解放的是**并发数量的上限**，不是让你放弃对阻塞点、ThreadLocal、外部连接池的治理。

面试官追问：怎么定位「上了虚拟线程反而变慢」？——先看 JFR 的 `jdk.VirtualThreadPinned` 事件找 pin 点（主要是 native/JNI/FFM 调用；`synchronized` 内阻塞自 JDK 24 已不 pin），再看载体线程数是否被打满；多数案例根因是「虚拟线程里跑了 CPU 密集任务」或「连接池没跟着扩」——虚拟线程放大的是并发请求量，下游连接池反而更早成为瓶颈。

**Q2：虚拟线程和响应式（WebFlux / Project Reactor）怎么选？**
解答：两者目标都是"高并发下少占平台线程"，路径相反——虚拟线程是**把阻塞写法变廉价**（沿用命令式代码），响应式是**把阻塞消除**（全异步、背压、算子链）。选虚拟线程：团队熟悉命令式、IO 密集、不想引入响应式学习曲线；选响应式：需要背压精细控制、流式处理、与响应式生态（R2DBC / Kafka Reactive）深度整合。注意：**Spring Boot 3.2+ 已支持虚拟线程执行器**（`spring.threads.virtual.enabled=true` 让 Tomcat/Spring MVC 用虚拟线程处理请求），很多场景下虚拟线程能替代响应式达到相似并发收益，且代码更易懂——这也是近年"响应式退热、虚拟线程升温"的原因。

面试官追问：虚拟线程时代还要学响应式吗？——需要但优先级降低：流式处理（SSE/无限流）、背压控制、Kafka Reactive 等场景仍是响应式主场；纯「高并发 Web 服务」场景虚拟线程 + 命令式代码已是更优默认解。

---

## 2. AI 编码助手与工程工作流

### 2.1 资深工程师的真实用法（不是"让它写整个模块"）

- **样板与重复代码**：DTO / 实体映射 / 脚手架 / 单测样板，生成后人工核对字段与边界；
- **测试补全**：给定函数让助手补边界用例、异常路径（比手写好覆盖率高）；
- **代码审查辅助**：让助手找潜在 NPE、并发隐患、资源未关闭、魔法数字；**最终由人拍板**，不盲信；
- **重构建议**："把这段 if-else 抽成策略模式""这个方法循环依赖怎么解耦"——助手给方案，人做决策；
- **文档与注释**：生成 API 文档草稿、复杂度说明。

### 2.2 防坑：AI 生成的代码怎么 review

- **隐性 bug 类型**：看似合理的错误 API 调用（ hallucinated API，调用的类/方法不存在或签名过期）、边界条件遗漏、并发线程安全问题、资源泄漏、过度设计；
- **应对策略**：① 让助手**引用它用的 API 来源/版本**，对不熟悉的调用必查官方文档；② 关键逻辑要求**附单元测试**，测试过不了就说明它没真懂；③ 安全敏感代码（鉴权、加密、SQL）一律人工复审；④ 把"AI 生成的代码"当作**初级工程师的 MR**来 review，而不是信任产物。

### 2.3 面试高频题

**Q3：你们团队用 AI 编码助手后，代码质量和交付速度有什么变化？你怎么管控风险？**
解答（话术框架）：效率上——样板/测试/文档提速明显，资深工程师把省下的时间投到架构与难点；质量上——**AI 不提升下限也不降低上限，它放大工程师本身的能力**，所以 review 标准不能降。管控：① 所有 AI 生成代码走正常 MR + CI + 人工 review；② 关键路径要求测试覆盖；③ 内部沉淀"哪些场景可信、哪些必须人工"（如加密/并发绝不盲信）；④ 知识库/RAG 把内部规范喂给助手，减少它乱编。结论是"AI 是杠杆，杠杆的支点还是工程师的判断力"。

面试官追问：AI 生成的单测覆盖率高，能直接信吗？——不能只看覆盖率：AI 倾向生成「容易写的快乐路径」，边界与异常路径恰恰是它偷懒的地方。评审时重点看断言质量（是否真的验证了行为）与边界用例覆盖，而不是行覆盖率数字。

---

## 3. 可观测性新趋势：OTel / eBPF / 持续剖析

### 3.1 OpenTelemetry：从"三家各一套"到"一套标准"

- **定位**：CNCF 毕业项目，统一 **Trace / Metric / Log** 三类信号的采集与导出（通过 OTLP 协议），后端可接 Prometheus、Jaeger、Tempo、商业 APM；
- **价值**：摆脱厂商锁定（以前 New Relic / 各类 APM 各写 SDK）， instrumentation 一次、后端随意换；Java 有 **javaagent 无侵入接入**（自动埋点 Servlet / JDBC / Kafka / Redis），业务代码零改动；
- **面试落点**：能讲清"为什么 OTel 取代各自 SDK"——标准化降低了接入与迁移成本，且 trace 与 metric 关联（exemplar）是排障关键。

### 3.2 eBPF：内核态的无侵入观测

- **能力**：在内核中挂载轻量程序，观测**网络、系统调用、文件 IO、调度**而不改应用代码、不需重启；
- **Java 场景**：传统 APM 看不到的"GC 之外的停顿"——`syscall` 阻塞、锁竞争的内核态、网络重传、容器 CPU 限流（cfs quota throttled）——eBPF 工具（如 Pixie、Cilium Hubble、自研）能直接看；
- **局限**：eBPF 看到的是**系统层**，Java 方法级火焰图仍需 async-profiler 这类用户态采样配合——两者互补。

### 3.3 持续剖析（Continuous Profiling）

- **传统痛点**：性能问题"上线后才发现慢"，临时开 profiler 又难复现；
- **持续剖析**：**生产环境常驻低开销采样**（CPU / 内存分配 / 锁），自动生成火焰图，能回放"昨天 14:00 这段延迟尖刺是哪个方法吃的 CPU"；
- **Java 主流**：async-profiler（CPU/alloc/lock 火焰图，低开销）、JFR（JDK Flight Recorder，内置、可连续记录）、以及 Pyroscope / OpenTelemetry 的 profiling 信号；
- **面试落点**：能讲清"持续剖析 = 把性能调查从'事后救火'变成'持续可观测'"，并与 trace 关联（哪个 trace 对应哪段 CPU 热点）。

### 3.4 面试高频题

**Q4：你们怎么发现"接口偶发慢 200ms"这种问题？**
解答：分层排查——① **Trace（OTel/Jaeger）** 看慢在哪一段 span（是 DB、RPC 还是自身）；② 若自身慢，开 **持续剖析火焰图** 看哪个方法吃 CPU / 是否锁竞争；③ 若内核态慢，上 **eBPF** 看 syscall 阻塞、网络重传、容器限流；④ 结合 **JFR** 看 GC/ safepoint 停顿。结论：现代排障是"trace 定位 + profiler 定量 + eBPF 补内核盲区"，而不是只盯日志和 CPU 曲线。

面试官追问：trace 显示慢在自身、火焰图却看不出热点怎么办？——考虑三类盲区：① 锁等待（火焰图显示 RUNNABLE 之外的等待要靠 lock 事件）；② GC/safepoint 停顿（JFR 看）；③ 内核态（网络重传/容器限流，上 eBPF）。偶发问题的终极武器是持续剖析的「时间回放」能力——回看出事时刻的火焰图而不是复现。

---

## 4. Java + AI 集成与 MCP 协议

### 4.1 工程范式：门面 + 工具调用 + RAG

- **门面封装**：Spring AI / LangChain4j 都已 GA（Spring AI 1.0 GA（2025-05）→ 1.1 GA（2025-11，MCP 注解模型/@McpTool、prompt caching、thinking 模式）→ **2.0 GA（2026-06，2.0 基线 Boot 4.1 + Framework 7.0.9 + MCP SDK 2.0，对应关系 1.x↔Boot 3.5 / 2.x↔Boot 4）→ 2.1.0 GA（2026-11-20）**；LangChain4j 2025-05 1.0 GA、当前 1.24.1（2026-11）），但 API 仍在演进——**生产应在门面层做薄封装**，屏蔽框架升级时的接口变动；
- **工具调用（Function Calling）**：把企业系统（订单、库存、CRM）暴露成工具，Agent 自主决定调用；Java 侧用 `@Tool` 注解声明，框架负责序列化与调度；
- **RAG**：检索增强生成，把内部知识库向量化，问答时先检索再生成（详见 31 章）；Java 的 VectorStore 抽象（PGVector / Redis / Milvus）已成熟。

### 4.2 MCP（Model Context Protocol）

- **是什么**：Anthropic 提出的开放协议，**标准化"模型如何连接外部工具与数据源"**——类似"AI 世界的 USB-C"，让任何模型、任何工具都能即插即用，不必为每个模型各写一套适配器；
- **版本**：**2024-11-05 初版规范发布，2025-06-18 重大修订**（引入更清晰的传输层、流式、Auth 规范）；**MCP Java SDK 2.0（2026-06-11 GA）→ 截至 2026-12 为 2.2.0**——2.0 对齐 2025-11-25 规范，**Streamable HTTP 成为优先传输、SSE 传输弃用**，1.x/0.x 转维护线；**2.2 新增 2026-07-28 规范的 stateless modern 协议**（重做 Streamable HTTP、彻底去会话，位于 `io.modelcontextprotocol.modern`）；
- **为什么重要**：在没有 MCP 前，每接一个工具要写一次模型专属 glue code；MCP 让"工具提供方"和"模型使用方"解耦——工具按 MCP 暴露，模型按 MCP 调用，复用同一协议；
- **Java 生态**：Spring AI / LangChain4j 均已支持 MCP client/server，可把现有 Spring Bean 直接暴露成 MCP 工具；
- **面试落点**：能讲清"MCP 解决的是 AI 工具集成的标准化问题，类比 LSP 之于编辑器——让工具生态可组合"。

### 4.3 面试高频题

**Q5：如果让你给公司系统接一个 AI Agent，让它查订单状态、改库存，你怎么设计？**
解答（架构话术）：① **工具层**：把"查订单/改库存"封装成 MCP 工具（带权限校验与审计），Agent 通过标准协议调用，不直接碰 DB；② **门面层**：用 Spring AI 的 `ChatClient` + `@Tool` 管理工具注册与调用，业务代码不耦合具体模型；③ **安全层**：工具调用必须鉴权、限流、留痕（Agent 误操作要可回溯）；④ **可观测层**：每次 LLM 调用记 trace + token 用量 + 工具调用链；⑤ **降级**：模型不可用时走规则引擎兜底。核心是"**Agent 只做决策编排，工具才是真相来源，所有写操作必须人在回路或强审计**"。

面试官追问：Agent 幻觉调用了不存在的工具参数怎么办？——三层防御：① 工具 schema 用 JSON Schema 强校验，非法入参直接拒绝并让模型重试；② 工具返回结构化错误码引导模型自我修正；③ 高危写操作（改库存）必须走人工确认或规则引擎二次校验，模型只有「提议权」没有「执行权」。

---

## 5. Java 25 LTS 面试要点（+ 26/27 增量）

### 5.1 哪些转正、哪些还在预览（版本体感的核心）

| 特性 | JEP | 状态（Java 25） |
|------|-----|----------------|
| **ScopedValue** | JEP 506 | ✅ **转正（标准 API）** |
| **Compact Object Headers** | JEP 519 | ✅ **转正**（24 实验 → 25 正式，降低对象头内存开销） |
| **Generational Shenandoah** | JEP 521 | ✅ **转正**（24 实验 → 25 正式，低停顿 GC 更稳） |
| **Module Import Declarations** | JEP 511 | ✅ 转正（单条 `import module` 引入整个模块 API） |
| **Flexible Constructor Bodies** | JEP 513 | ✅ 转正 |
| **Compact Source Files & Instance Main** | JEP 512 | ✅ **转正**（445→463→477→495 四次预览后 25 定稿；此前多份资料误记为 25 预览） |
| **Key Derivation Function API** | JEP 510 | ✅ 转正 |
| **Structured Concurrency** | JEP 505 | ⚠️ **第五次预览，仍未转正** |
| **Primitive Types in Patterns** | JEP 507 | ⚠️ 第三次预览（Valhalla 方向） |
| **Vector API** | JEP 508 | ⚠️ 第十次孵化（仍孵化） |
| **Stable Values** | JEP 502 | 🔶 预览（替代部分延迟初始化场景） |

**25→26→27 增量（2026-09 核实）**：

| 版本 | GA | 转正/正式 | 预览与孵化 | 关键移除 |
|---|---|---|---|---|
| 26 | 2026-03-17 | HTTP/3 for HttpClient（517）、AOT 对象缓存任意 GC（516）、深反射改 final 告警（500）、G1 减同步提吞吐（522）、**Applet API 移除（504）** | 结构化并发第 6 次（525）、Lazy Constants 第 2 次（526，**Stable Values 改名 StableValue→LazyConstant**）、Primitive Types 第 4 次（530）、PEM 第 2 次（524）、Vector 第 11 孵化（529） | **Thread.stop() 删除**、jdk.jsobject 模块、MaxRAM/AggressiveHeap 等 GC 标志废弃 |
| 27 | 2026-09-15 GA | **G1 全环境默认 GC（523）**、**紧凑对象头默认开启（534，对象头 96→64bit）**、TLS 1.3 后量子混合密钥交换（527）、JFR 进程内数据脱敏（536） | 结构化并发第 7 次（533）、Lazy Constants 第 3 次（531）、Primitive Types 第 5 次（532）、PEM 第 3 次（538）、Vector 第 12 孵化（537） | **JVMCI 整体移除**（JDK-8382582）、**`-noverify`/`-Xverify:none` 移除**（JDK-8373481）、`UseCompressedClassPointers` obsolete（JDK-8363996） |
| 28（2027-03 预定） | **结构化并发转正（543）**、PEM 转正（542）、Generational Shenandoah 默认开启（535）、AOT 代码编译（544）、ZGC 自适应堆/更快启动（545/546） | **Value Objects 首次预览（401）**、Strict Field Init 预览（539）、Lazy Constants 第 4 次（547）、Simple JSON API 孵化（540）、Vector 第 13 孵化（548） | macOS/x64 端口进入弃用（541） |

面试要点：**26/27 都没有把任何预览特性转正**；**JDK 28（2027-03）JEP 清单已定（2026-11 核实）**：结构化并发 **JEP 543 转正**、PEM 转正（542）、**JEP 401 Value Objects 首次预览**、Generational Shenandoah 默认开启（535）、AOT 代码编译（544）、Simple JSON API 孵化（540）；Valhalla 值类型 **JEP 401 已于 2026-07-31 合入 mainline**——"25/26/27 无值类，28 才有首个预览"，但 28 仍是预览，**GA 时间未定**（Brian Goetz 只表态过「29 就转正过于乐观」，未给出 30+ 的时间表）；下一个 LTS 是 29（2027-09）。

### 5.2 面试怎么答 Java 25（与 26/27）

- **能讲清"转正 vs 预览"的差异**：ScopedValue 已可生产使用（替代 ThreadLocal 的首选），结构化并发**仍预览、不建议生产强依赖**（但 JEP 543 已列入 JDK 28 清单转正，API 已定型：第七次预览中 `FailedException` 改为 `ExecutionException`）；
- **Compact Object Headers 的价值**：对象头从 128/96 位降到更小，海量小对象场景下**堆内存占用显著下降、GC 压力减轻**——这是"看似底层、实则影响吞吐"的点；
- **Generational Shenandoah 转正**：低停顿 GC 走向成熟，对延迟敏感服务是利好；
- **趋势判断**：Java 在"降低内存开销（Lilliput/Compact Headers）"和"并发模型现代化（虚拟线程/结构化并发/ScopedValue）"两条线上持续发力，面试能点出这两条主线。

### 5.3 面试高频题

**Q6：Java 25 相比 21，你最该关注哪几个变化？为什么？**
解答：① **ScopedValue 转正**——终于有官方推荐的"方法间安全传值"替代 ThreadLocal，配合虚拟线程更自然；② **Compact Object Headers 转正**——对象头瘦身，内存与 GC 双收益；③ **Generational Shenandoah 转正**——低停顿 GC 可用；④ **结构化并发仍预览**——说明并发 API 还在打磨，生产先用虚拟线程 + `ExecutorService` 即可，别急着上 `StructuredTaskScope`。一句话：**25 是"内存与并发现代化"的 LTS，但并发新 API 还没完全定型**。

面试官追问：ScopedValue 和 ThreadLocal 的核心差异是什么？——三点：① 不可变（写入即绑定，作用域结束自动失效，无「忘记 remove」的泄漏问题）；② 有界生命周期（只在 `ScopedValue.where(...).run(...)` 作用域内可见，天然适配虚拟线程海量实例）；③ 继承语义显式（`CallableOp` 才共享给子任务，不像 InheritableThreadLocal 隐式复制）。代价是 API 心智模型从「set/get」变成「函数式作用域」，老代码迁移需要改造。

---

## 6. 初学者怎么用本章（新手视角的热点导航）

> 🧭 本章各热点的前置依赖与最低理解门槛如下——按需选读，不必求全：

| 热点 | 需要先懂什么 | 初级岗最低要求 | 资深 ★ 才需要的深度 |
|------|--------------|----------------|---------------------|
| 虚拟线程（§1） | 线程池基本模型（03 章 §8）、00 章 §6 对照 1 | 能说出适用场景与迁移第一步 | JFR 观测 pinning、ThreadLocal 放大、压测对比方法论 |
| AI 编码协同（§2） | 正常的 MR/CI 流程（22 章 §4） | 知道「AI 代码也要 review」 | 幻觉 API 治理、内部知识库 RAG 接入、安全红线 |
| OTel/eBPF/持续剖析（§3） | 监控三支柱概念（29 章 §1-2） | 知道 OTel 是统一标准 | trace-profiler 关联排障、eBPF 补内核盲区的具体案例 |
| MCP 与 Java+AI（§4） | Function Calling 概念、31 章 §3-4 | 能讲清 MCP 类比 USB-C | 工具鉴权审计、Agent 写操作的人在回路设计 |
| Java 25 LTS（§5） | 02 章 GC 主线 + 03 章虚拟线程 | 分清「转正 vs 预览」 | Compact Headers 的堆收益量化、Gen Shenandoah 选型权衡 |

**给初学者的三句话总结**：① 这些热点面试问到的形态是「你用过吗/怎么看」，不是让你背规范细节；② 每个热点都建立在老知识上——虚拟线程长在线程模型上、MCP 长在 RPC 治理上、OTel 长在监控体系上，把对应章节学扎实，热点只是「新瓶装旧酒 + 一层新接口」；③ 版本类考点（Java 25）答「哪个转正哪个预览」即可拿基础分，展开收益分析才是加分项。

### 6.1 本节高频面试题

**Q7：团队想引入虚拟线程 / AI 编码助手这类新技术，你的评估流程是什么？（考察技术决策过程，初级可只答前两步）**

面试官追问：试点达标后推广，最大的隐性成本是什么？——组织成本而非技术成本：规范更新（code review checklist 要加 AI 相关条目）、存量代码风格冲突、以及「部分人用部分人不用」带来的维护割裂。所以第⑤步的团队规范比 POC 本身更重要。

解答：① **明确问题**：先说清要解决什么痛点（连接池打满？样板代码耗时？），没有痛点的新技术不引入；② **小范围试点**：选一个非核心服务/模块做 POC，定好评估指标（吞吐/P99/研发效率）；③ **风险盘点**：虚拟线程看 pinning 与 ThreadLocal；AI 助手看幻觉与安全红线；④ **回退方案**：试点不达标如何退回；⑤ **推广沉淀**：形成团队规范（哪些场景可用/禁用），而不是个人英雄主义。资深 ★ 追加：给出量化试点数据与「引入后六个月复盘」机制。

---

## 7. 迁移决策表：JDK 17→21→25 与 Boot 3→4

> 版本事实以 [01 章](01-java-core.md)（Java 8~27 全景）与 [14 章](14-spring-boot.md)（Boot 4 差异注记）为准，本节只做迁移决策：每一步改什么、风险在哪、怎么验证。截至 2026-12，JDK 25 是最新 LTS、Boot 4.2 是当前主线、Boot 3.5 OSS 支持已终止——「升不升」在多数团队已不是问题，「按什么顺序升、怎么证明没升坏」才是。

### 7.1 JDK 17→21：虚拟线程是主菜，强封装是暗礁

| 项 | 内容 |
|---|---|
| 关键变化 | 虚拟线程转正（JEP 444）、记录模式/模式匹配 switch 转正、SequencedCollection；GC 侧分代 ZGC 引入（JDK 21 需显式开启分代模式，23 起默认，见 [02 章](02-jvm.md)） |
| 风险点 | 内部 API 强封装继续收紧（反射 `java.base` 内部类直接失败）；旧版字节码工具（ASM、Mockito、Lombok 等）不识新 class 文件版本；`ThreadLocal` 在虚拟线程下放大 |
| 验证手段 | 先升依赖与构建工具再升 JDK；全量测试 + 启动冒烟；虚拟线程单独灰度（§1 迁移套路），不要与 JDK 升级同批上线 |

### 7.2 JDK 21→25：收益在运行时，风险在默认值

| 项 | 内容 |
|---|---|
| 关键变化 | ScopedValue 转正（JEP 506）、紧凑对象头转正（JEP 519，27 起默认）、分代 Shenandoah 转正（JEP 521）、结构化并发仍预览（勿生产强依赖，见 §5） |
| 风险点 | `synchronized` pinning 已于 JDK 24 修复（JEP 491），21 上为绕 pinning 做的改造可回收；安全与 TLS 默认值演进（27 起后量子混合密钥交换，见 §5）；废弃 API 的最终移除批次 |
| 验证手段 | 压测对比吞吐/P99/堆占用（紧凑对象头的内存收益要量化，见 §6 表）；GC 日志对比停顿分布；预览特性一律不上生产路径 |

### 7.3 Boot 3→4：模块化重构是主要体力活

| 项 | 内容 |
|---|---|
| 关键变化 | Framework 7 + Jakarta EE 11 基线；模块化重构：starter 改名（如 `spring-boot-starter-webmvc`）、Flyway/Liquibase 需显式 starter、过渡桥梁 `spring-boot-starter-classic`；RestTemplate deprecated、Undertow 移除（详见 14 章版本注记） |
| 风险点 | 自定义自动配置与内部 API 依赖被模块化打碎；第三方 starter 未出 Boot 4 兼容版；配置键与默认值变化导致行为静默漂移 |
| 验证手段 | 先升到 3.5 末线清完废弃 API 再跨 4；用官方迁移指南逐项核对；集成测试覆盖自动配置装配结果（断言关键 Bean 存在），灰度对比错误率与延迟 |

### 7.4 迁移顺序与决策原则

1. **一次只升一层**：JDK 与 Boot 不要同批跨大版本，出问题分不清是哪层；推荐顺序是先 JDK（17→21→25）稳住运行时，再 Boot 3→4；
2. **依赖先行**：构建工具、字节码库、中间件客户端先升到兼容版本，框架与 JDK 最后动；
3. **验证分三层**：编译与单测（抓 API 移除）→ 集成测试（抓装配与行为漂移）→ 灰度压测对比（抓性能与默认值变化）；
4. **回滚预案**：制品与运行时版本绑定发布，JDK 升级同样走灰度与自动止损（见 [22 章](22-engineering-practice.md) §3.3 灰度 checklist）；
5. **停在 LTS**：生产基线选 LTS（当前 25），非 LTS 只做前瞻验证；Boot 跟随受支持线，3.x 存量系统把迁 4 排进路线图而非等漏洞逼宫。

**Q8：团队还在 JDK 8 + Boot 2.x，你怎么规划升级路线？**

解答：不跳步直达最新，按 LTS 台阶走：先 8→17（强封装与 javax→jakarta 是最大体力活，Boot 同步 2→3），稳定一个周期后再 17→21（拿虚拟线程收益）、21→25 与 Boot 3→4。每步独立发版、独立验证、独立回滚；用依赖扫描先盘点不兼容库（内部 API 反射、旧字节码工具），把体力活量化成清单再排期。面试落点：**升级是风险管理项目，不是版本号追新**——讲清顺序、验证与回滚，比背新特性清单更显资深。

---

## 考点速查表

| 热点 | 必会要点 | 易错点 |
|------|---------|--------|
| 虚拟线程 | JDK 24 JEP 491 起 `synchronized` 不再 pin；native/JNI/FFM 调用期间仍会 pin；IO 密集才收益；迁移先换执行器再看 JFR | 误以为"虚拟线程万能"——CPU 密集收益有限；仍把 `synchronized` 长阻塞当成 pin 源 |
| AI 编码助手 | 杠杆而非代写；review 标准不降；关键路径要求测试 | 盲信 hallucinated API；安全/并发代码不复审 |
| 可观测性 | OTel 统一 trace/metric/log；eBPF 补内核盲区；持续剖析常驻采样 | 只盯日志/CPU 曲线，不会用 trace+profiler 联动 |
| MCP | 2024-11 初版 / 2025-06 修订；标准化"模型连工具" | 与 Function Calling 混淆（MCP 是协议层，FC 是模型能力） |
| 迁移决策 | 一次只升一层：先 JDK 后 Boot；依赖先行；编译/集成/灰度三层验证；生产停 LTS |
| Java 25~27 | 25：ScopedValue/Compact Headers/Gen Shenandoah/JEP 512 转正；26：HTTP/3+Applet 移除；27（2026-09-15 GA）：G1 全默认+紧凑对象头默认+JVMCI 移除；结构化并发 JEP 543 已列入 28 转正，JEP 401 Value Objects 已列入 28 预览 | 误以为结构化并发已转正可生产强依赖；误以为 512 是预览；误以为 Valhalla 28 就 GA |

> 本章为新增热点章节（2026-08 补充、2026-09 JDK 27 GA 事实全量复查：G1 默认 GC、紧凑对象头默认、JVMCI 移除、JEP 543/JEP 401 展望 JDK 28、Spring Boot 4.1、Spring AI 2.0、MCP SDK 2.0 等；2026-11 复查：JDK 28 JEP 清单确定（543 转正/401 预览）、Spring Boot 4.2 GA、Spring AI 2.1.0、MCP SDK 2.2.0（stateless modern 协议）、LangChain4j 1.24.1 等）。内容随生态演进需定期复查。版本事实以 OpenJDK JEP 页面与各项目官方发布说明为准。


## 来源与版本

- [OpenJDK JEP 索引](https://openjdk.org/jeps/0) 与各 JDK 项目页：特性状态与目标版本
- [Spring Boot Reference](https://docs.spring.io/spring-boot/reference/)、[Spring AI Reference](https://docs.spring.io/spring-ai/reference/)、[MCP 官方站](https://modelcontextprotocol.io/)
- 本章为热点追踪，版本事实衰减最快，引用前请按上列官方页复核

> 断言类别说明：本章结论分为四类——**官方事实**（以上列官方文档/发布说明为准）、**源码推导**（基于公开源码阅读，版本差异处已注明）、**生产经验**（量级与阈值为经验值，非官方承诺）、**面试常见说法**（流传口径，已尽量标注与官方事实的出入）。性能数字未注明测试条件者均为量级估算。

---

[⬅️ 上一章](31-ai-system-architecture.md) · [📖 返回目录](README.md) · [➡️ 下一章](33-jvm-production-troubleshooting.md)
