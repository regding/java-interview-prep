# java-interview-prep 版本更新差分（2026-10-10）

> 基于 2026-09-09 版本基线，逐项核实最新稳定版后生成。仅列有变化的条目。

---

## 1. Redis（06-redis.md）

| 位置 | 旧值 | 新值 | 来源 |
|---|---|---|---|
| L5 版本注记 | 最新 8.10.1 | 最新 **8.10.2** | [GitHub Releases](https://github.com/redis/redis/releases) |

**变更类型**：patch 版本升级（8.10.1 → 8.10.2，bug fix）

---

## 2. Elasticsearch（07-elasticsearch.md）

| 位置 | 旧值 | 新值 | 来源 |
|---|---|---|---|
| L53 版本表 | 最新 9.4.6 | 最新 **9.4.7** | [GitHub Releases](https://github.com/elastic/elasticsearch/releases) |

**变更类型**：patch 版本升级（9.4.6 → 9.4.7，含安全修复）

---

## 3. Netty（11-netty.md）

| 位置 | 旧值 | 新值 | 来源 |
|---|---|---|---|
| L5 版本注记 | 当前 4.2.17.Final | 当前 **4.2.19.Final** | [netty.io](https://netty.io/downloads.html) |
| L5 版本注记 | 4.1.137.Final | **4.1.139.Final** | [netty.io](https://netty.io/downloads.html) |

**变更类型**：patch 版本升级（4.2.17 → 4.2.19，bug fix + security；4.1.137 → 4.1.139）

---

## 4. ZooKeeper（10-zookeeper.md）

| 位置 | 旧值 | 新值 | 来源 |
|---|---|---|---|
| L5 版本注记 | current 最新 3.9.5 | current 最新 **3.9.6** | [zookeeper.apache.org](https://zookeeper.apache.org/releases.html) |
| L5 版本注记 | stable 3.8.6 | stable **3.8.7** | [zookeeper.apache.org](https://zookeeper.apache.org/releases.html) |

**变更类型**：patch 版本升级（3.9.5 → 3.9.6 bug fix；3.8.6 → 3.8.7）

---

## 5. Axon Framework（27-event-driven-cqrs.md）

| 位置 | 旧值 | 新值 | 来源 |
|---|---|---|---|
| L143 | v5.3.1 | **v5.3.3** | [GitHub Releases](https://github.com/AxonFramework/AxonFramework/releases) |

**变更类型**：minor 版本升级（5.3.1 → 5.3.3，含 Async-Native API 改进；另有 v5.4.0-RC1 预览）

---

## 6. Nginx（12-dubbo-nginx.md）

| 位置 | 旧值 | 新值 | 来源 |
|---|---|---|---|
| L452 版本现状 | stable 1.30.4 | stable **1.30.5** | [nginx.org](https://nginx.org/) |
| L452 版本现状 | mainline 1.31.5 | mainline **1.31.6** | [nginx.org](https://nginx.org/) |

**变更类型**：patch 版本升级（1.30.4 → 1.30.5、1.31.5 → 1.31.6，含 CVE-2026-90439 安全修复）

---

## 7. Spring Framework（14-spring-boot.md）

| 位置 | 旧值 | 新值 | 来源 |
|---|---|---|---|
| L5 版本现状 | Spring Framework 7（无具体版本） | Spring Framework **7.0.9** | [docs.spring.io](https://docs.spring.io/spring/reference/7.0-SNAPSHOT/index.html) |

**变更类型**：补充具体版本号（7 → 7.0.9，当前 stable）

---

## 无变化确认（已核实仍为最新）

| 组件 | 库内版本 | 核实结果 |
|---|---|---|
| Spring Boot | 4.1.1 | ✅ 仍为最新（2026-08-20 GA） |
| Kafka | 4.3.1 | ✅ 仍为最新（2026-06-25 GA） |
| MySQL | 9.7 LTS | ✅ 仍为最新（2026-04-21 GA） |
| Dubbo | 3.3.6 | ✅ 仍为最新（Maven Central） |
| Kubernetes | 1.37 | ✅ 仍为最新（2026-08-26 GA） |
| Spring AI | 2.0.1 | ✅ 仍为最新 |
| LangChain4j | 1.20 | ✅ 仍为最新（2026-09-05 GA） |
| RocketMQ | 5.5.1 | ✅ 仍为最新 |
| MyBatis | 3.5.19 | ✅ 仍为最新 |
| JDK | 27 GA (2026-09-15) | ✅ 仍为最新 |

---

## 汇总

- **需更新**：7 处（涉及 7 个文件）
- **无变化**：10 处
- **变更性质**：全部为 patch/minor 版本号更新，无 API 变更、无架构调整、无原理性修改
- **风险等级**：低（仅版本号文本替换，不涉及内容改写）
