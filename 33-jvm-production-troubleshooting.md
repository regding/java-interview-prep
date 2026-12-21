[⬅️ 上一章](32-emerging-trends.md) · [📖 返回目录](README.md) · [➡️ 下一章](34-security-supply-chain.md)
# 33 · JVM 生产问题排查（面试答题框架版）

> 主讲版本：JDK 21/25 LTS 排查语境（JDK 27 默认变化注明）；核实日期：2026-12-21
> **定位声明**：本章是面试答题框架版，只保留「怎么讲、怎么分流、怎么应对追问」。生产排查的事实、命令与操作细节以姊妹库 [java-troubleshooting-handbook](https://github.com/regding/java-troubleshooting-handbook) 为**唯一权威源**；本章与 handbook 说法不一致时，以 handbook 为准。每节末给出 handbook 对应章链接，线上真出事请直接查 handbook，不要照本章答题提纲操作。

> **📌 30 秒速览**
> 1. 排查四步法口诀：**保现场 → 定症状 → 缩范围 → 验根因**；止血优先于根因，但止血前必须留证据。
> 2. OOM 不是一种病，是 7 种标准短语共用一个名字——`OutOfMemoryError:` 后面的短语才是病灶；signal 类进程崩溃不是 OOM，单列分流。
> 3. 泄漏判据：**FGC 后老年代不回落 + 两次 dump 对比持续上涨**；只涨到平台期是容量问题。
> 4. CPU 100% 先分 us（应用）/ sy（内核），us 高走「top -Hp → 十六进制 nid → jstack 三连拍」。
> 5. 工具选型一句话：趋势看监控，现场用 jcmd/jstack，热点上 profiler，深挖开 MAT，动态追踪 Arthas；JFR 常驻是「出事后有数据」的保险。

> **与 02 章的分工**：02 章讲 JVM 原理（内存结构/GC/JIT）与排查原理级概述；本章讲面试时排查题的答题结构。原理问题回 02 章，操作细节去 handbook。

**本章怎么用**：面试前一天只看 30 秒速览 + 考点速查表；系统复习按 §1→§5 顺序，每节先背分流表再做面试题；被问到操作细节（具体命令参数、容器环境、参数取值）时，答题中点到为止，细节查 handbook 对应章——面试官考的是判断链，不是命令背诵。

**45 秒答题模板**（任何排查题的开场白）：
> 「我先保现场再止血：留 GC 日志和线程栈，必要时摘流量。然后定症状，把问题归到内存、GC、CPU、线程、环境哪一类，分清主因和伴生现象。接着沿线程、代码、下游、环境逐层缩范围，每层给排除证据。最后验根因：修复后看指标是否恢复，并补监控防复发。具体到这个场景……」

开场白之后再进入对应分流表（OOM 看 §2、泄漏看 §3、CPU 看 §4），整道题就有骨架、有证据、有闭环。

---

## 1. 排查四步法：答题结构

面试问「线上出问题怎么排查」，不要一上来报命令名。按四步讲，每步说清**目的 + 典型动作 + 判断标准**，这就是资深与初级的分界。

```mermaid
flowchart LR
    A["① 保现场<br/>先留证据再止血"] --> B["② 定症状<br/>归入五大类"]
    B --> C["③ 缩范围<br/>线程→代码→依赖→环境"]
    C --> D["④ 验根因<br/>修复后对比闭环"]
```

| 步骤 | 答题要点 | 面试官在听什么 |
|------|---------|---------------|
| ① 保现场 | 先抓无损的（GC 日志、jstack 三连拍），再抓有代价的（heap dump 默认请求 Full GC，要评估停顿）；止血手段按现场损失排序：摘流量 < 回滚 < 扩容 < 重启 | 有没有「重启大法」前留证据的意识 |
| ② 定症状 | 归入内存/GC/CPU/线程/环境五大类；多症并发先分主因与伴生（如内存泄漏 → GC 风暴 → CPU 高，主因在内存） | 会不会被伴生症状带偏 |
| ③ 缩范围 | 沿「线程状态 → 代码行 → 下游依赖 → 容器/OS」逐层排除，每层给出排除证据 | 排查是收敛的还是发散猜测 |
| ④ 验根因 | 改完看指标恢复；能复现做最小复现，不能复现用排除法 + 同类故障印证；最后沉淀监控/告警防复发 | 有没有验证闭环，还是「改完就跑」 |

**症状路由速答**（定症状这一步的展开，被追问「怎么归类」时用）：

| 症状 | 第一证据 | 先排除什么 |
|------|---------|-----------|
| 接口超时/错误率涨 | 监控分接口看、jstack 线程状态分布 | 是全接口还是单接口、是本机还是下游 |
| 内存涨/OOM | GC 日志 + 老年代曲线 | 泄漏 vs 容量（见 §2、§3） |
| GC 频繁/停顿长 | jstat 采样 + GC 日志原因短语 | 分配速率过高还是回收跟不上 |
| CPU 高 | top 分 us/sy | GC 烧 CPU 还是业务热点（见 §4） |
| 线程卡死/假死 | jstack 三连拍看 BLOCKED/WAITING 分布 | 死锁、锁竞争、下游无超时 |
| 进程消失/反复重启 | 退出码 + 容器事件 | 137 来源、探针、发布脚本 |

**止血手段排序**（按现场损失从小到大，答「先止血还是先查因」时用）：摘流量（秒级、无损）→ 回滚版本（发布后问题）→ 扩容稀释（容量型）→ 调参重启（参数型根因）→ 直接重启（泄漏/假死，堆内数据丢失，重启前至少留 jstack 与 GC 日志）。原则一句话：**止血优先于根因，但止血前必须留证据**——没有证据的止血，等于把下一次故障的线索也一起删了。

**工具选型速答**（被问「用什么工具」时一句带过，不要展开命令清单）：`jcmd` 是现代统一诊断入口（Thread.print≈jstack、GC.heap_dump≈jmap -dump、VM.flags 看生效参数）；`jstat -gcutil` 看 GC 趋势；JFR 低开销（default 档约 1% 量级）可常驻、事后复盘；Arthas 做在线动态追踪（watch/trace 大流量方法有红线）；MAT 离线分析 heap dump（支配树 retained size + Path to GC Roots）；async-profiler 出火焰图看热点（横轴是采样占比、找平顶）。

**常见误区速答**：上来就重启不留现场；单帧 jstack 下结论（栈时刻在变，要三连拍或火焰图）；watch 大流量入口方法（求值开销 × QPS）；MAT Leak Suspects 只是嫌疑、必须 Path to GC Roots 验证；以为 JFR 开销大不敢常驻。

### 本节面试题

**Q1：线上服务突然大量超时，排查顺序？如果所有工具都显示正常呢？**

答：按四步法：①保现场（jstack 三连拍 + GC 日志备份）；②定症状（全部接口还是个别接口超时）；③缩范围（线程大面积状态 → 代码 → 下游）；④验根因。追问「工具都正常」：问题大概率不在 JVM 层——网络丢包重传、DNS、磁盘 IO await、宿主机争抢；也可能是周期性毛刺没抓到，上 JFR 常驻等下一次。

**Q2：生产环境能不能开 JFR？开销多大？**

答：能。default 档常驻开销约 1% 量级，profile 档更高、排查期按需叠加；`path-to-gc-roots=true` 收集耗时大，只在怀疑泄漏时临时开，不要写进常驻基线。JDK 25 的 JEP 520（`jdk.MethodTiming`/`jdk.MethodTrace` 确定性方法计时/追踪）让方法级观测更精确，JEP 518 则是 JFR Cooperative Sampling（采样协同、降低采样偏差），两者别混为一谈；JDK 27 JEP 536 加记录脱敏，常驻合规顾虑更小。

> 📖 操作版：[handbook 01 · 方法论与工具箱](https://github.com/regding/java-troubleshooting-handbook/blob/main/01-methodology-toolbox.md)（四步法全量、工具矩阵、命令速查与危险操作警告）。

---

## 2. OOM 7 种分流决策表

答题第一句先立口径：`OutOfMemoryError:` 共 **7 种标准短语**，短语即病灶；native/OS 层 signal 类崩溃（退出码 137 等）**不是 OOM**，单列分流。这一句先说清，后面怎么展开都不会乱。

| 短语 | 第一判断 | 答题展开方向 |
|------|---------|-------------|
| `Java heap space` | 泄漏还是容量：老年代持续攀升不回落 = 泄漏；涨到平台期 = 容量/峰值 | 泄漏走两次 dump + MAT 支配树找引用链；容量走对象构成优化（分页/缓存淘汰/懒加载）或调堆 |
| `GC overhead limit exceeded` | GC 占用 >98% 且回收 <2%，JVM 主动抛错保命 | 本质同 heap space，但堆「回收不动」；查不可达对象创建速率 |
| `Metaspace` | 动态类生成失控：代理类无限生成、类加载器泄漏、脚本引擎动态编译 | 查类加载器数量与各自加载类数，暴涨者即源头（`GC.class_stats` 仅 JDK 8–13 可用、JDK 8 需解锁诊断选项且默认触发 FGC，JDK 15 已移除；JDK 11+ 答 `VM.metaspace`/`VM.classloader_stats` + MAT——说清版本边界是加分项） |
| `Compressed class space` | 压缩类空间有独立上限（默认 1G），常先于 Metaspace 总量触顶 | 不是「Metaspace 填满才报」；调 `CompressedClassSpaceSize` 或修动态类生成 |
| `unable to create new native thread` | 线程数超 OS 限制或线程栈内存超限 | 数线程、看线程名分布找疯狂建线程者；根治是线程池统一管理/虚拟线程替代万级平台线程 |
| `Direct buffer memory` | 堆外超 `MaxDirectMemorySize`，DirectByteBuffer/Netty 未释放或 Cleaner 回收延迟 | 查 Netty 泄漏检测日志；RSS 远大于 Xmx、堆健康进程却死，是堆外问题签名 |
| `Requested array size exceeds VM limit` | 请求的数组长度超过 VM 上限（约 Integer.MAX_VALUE） | 查按外部输入计算数组长度的代码（如按文件大小/分页参数预分配 byte[]、集合扩容溢出），先校验长度再分配 |
```mermaid
flowchart TD
    OOM["读 OutOfMemoryError: 后的短语"] --> H{"heap space / GC overhead?"}
    H -->|"是, 老年代不回落"| Leak["泄漏: 两次 dump + MAT"]
    H -->|"是, 涨到平台期"| Cap["容量: 优化对象或调堆"]
    H -->|"否"| M{"Metaspace / Compressed class space?"}
    M -->|"是"| Cl["动态类生成/类加载器泄漏"]
    M -->|"否"| T{"native thread / Direct buffer / array size?"}
    T -->|"是"| Th["线程数/堆外/超大数组分别分流"]
    T -->|"否/无短语进程消失"| Sig["signal 类崩溃, 不是 OOM, 查退出码来源"]
```

| （非 OOM）退出码 137 | SIGKILL 来源多种：OOM Killer、cgroup 限额、探针超时、人为 kill | 先确认来源（dmesg / kubectl describe 的 Last State）再排查，别直接当 OOM |

### 本节面试题

**Q1：线上 OOM 了，完整排查流程？**

答：1) 先保命：看日志确认短语类型，确认 `HeapDumpOnOutOfMemoryError` 已开；2) 按上表分流，heap 类先分泄漏 vs 容量；3) 泄漏拿 dump 用 MAT 支配树定位「谁持有它」；4) 修复后灰度 + 压测验证。资深加分：先看最近变更——上线 diff 往往直接指向根因。

**Q2：Metaspace OOM 和 Compressed class space OOM 怎么区分？**

答：前者是元空间总量触顶，后者是其中压缩类空间（默认 1G 独立上限）先触顶——后者出现时 Metaspace 总量可能还远未满。根因同源（动态类生成/类加载器泄漏），但调参对象不同：一个调 `MaxMetaspaceSize`，一个调 `CompressedClassSpaceSize`，答错参数就是没分清。

**Q3：没开 HeapDumpOnOutOfMemoryError 怎么办？**

答：进程还活着就手动抓 dump；已挂只能靠日志与 GC 历史曲线复盘，并补参数等复现。规范结论：生产默认开启自动 dump（同时说清 dump 的停顿与磁盘代价要预先评估）。

> 📖 操作版：[handbook 03 · OOM 全场景](https://github.com/regding/java-troubleshooting-handbook/blob/main/03-oom-scenarios.md)、[handbook 10 · 堆外与容器](https://github.com/regding/java-troubleshooting-handbook/blob/main/10-offheap-container.md)。

---

## 3. 内存泄漏经典模式速答

**先分清三件事**（面试最爱混问）：泄漏 = FGC 后老年代不回落、持续单调上涨；正常缓存 = 稳定在水位、有淘汰；容量不足 = 峰值触顶、FGC 后回落。确认泄漏的标准动作：间隔数小时两次 heap dump，Histogram 对比增长最快的类 → 支配树看 retained → Path to GC Roots 定位代码行。

```mermaid
flowchart LR
    A["怀疑泄漏"] --> B["两次 dump 间隔数小时"]
    B --> C["Histogram 对比<br/>增长最快的类"]
    C --> D["支配树 retained 排序"]
    D --> E["Path to GC Roots<br/>定位代码行"]
    E --> F["修复 + 灰度验证曲线平台化"]
```

**经典模式清单**（本表为 handbook 04 章模式清单的精简合并版，只保留面试高频项、条目与 handbook 不一一对应；经验归纳、**不是有出处的排名**，面试别报「Top10」名次；挑 3~4 个能展开的讲，不要背全表）：

| 模式 | 一句话根因 | 防御 |
|------|-----------|------|
| 无界静态集合当缓存 | static Map 只 put 不删 | Caffeine：maximumSize + expireAfterWrite |
| ThreadLocal 忘 remove | 线程池复用，value 强引用永不释放 | try-finally 里 remove |
| 监听器只注册不注销 | addListener 无对应 remove | 生命周期对称管理 |
| ClassLoader 泄漏 | 热部署/动态生成新 loader 被强引用 | 复用 loader、显式 close |
| 连接/流未关闭 | 异常路径跳过 close | try-with-resources |
| equals/hashCode 缺失或可变 key | entry 入 Map 后取不回、删不掉 | 不可变键 + 补齐两方法 |
| 子系统持有外部大对象 | Session/Context 塞全量数据 | 只存标识，数据外置 |
| native 资源未释放 | DirectBuffer/JNI/ZipFile | 显式 release/close |
| 过期引用堆积 | 数组池化不清尾元素 | 归还时清空槽位 |

**案例速讲（老年代攀升型泄漏）**：症状是老年代 FGC 后逐日攀升、两周后逼近上限。两次 dump 对比增长最快的是业务对象 `OrderInfo`，支配树 retained 几乎全挂在一个静态无界 `Cache` Map 上——代码里有清理逻辑，但清理条件恒 false（时间比较写反），从未触发。修复：换 Caffeine（maximumSize + expireAfterWrite）并灰度观察老年代曲线平台化。**结论句**：「清理逻辑存在但从未触发」比「根本没写清理」更隐蔽——review 时看到清理代码就放行，恰恰漏掉条件恒假这类 bug；泄漏防御要靠有界容器兜底，而不是靠手写清理的正确性。

### 本节面试题

**Q1：怎么确认是泄漏不是容量不够？**

答：两个判据：①老年代 FGC 后是否回落；②两次 dump 对比某类实例是否单调增长。追问缓存应用：看增长有无上限、有无淘汰策略——有界缓存涨到水位是正常，无界增长才是泄漏。

**Q2：拿不到 dump（大堆/权限/合规）怎么查泄漏？**

答：退而求其次用趋势证据：直方图周期采样看哪类单调增长、JFR 分配事件看分配热点、Arthas 在线查静态集合大小。结论强度弱于 dump 对比，要明说这是「嫌疑定位」不是「实锤」，并推动补齐 dump 通道（自动 dump 配置、磁盘预留、脱敏流程）。

**Q3：ThreadLocal 为什么泄漏？**

答：ThreadLocalMap 的 Entry key 是弱引用、**value 是强引用**：线程存活 → map 存活 → value 永远可达；key 被回收后留下 key=null 的脏条目。线程池复用 + set 后不 remove 是典型场景，防御是 finally 里 remove。

> 📖 操作版：[handbook 04 · 内存泄漏](https://github.com/regding/java-troubleshooting-handbook/blob/main/04-memory-leak.md)（MAT 实操、运行时轻量排查）。

---

## 4. CPU 飙高四步定位答题框架

```mermaid
flowchart TD
    S["CPU 飙高"] --> Q1{"us 高还是 sy 高?"}
    Q1 -->|"us 高"| Q2{"GC 在烧 CPU?"}
    Q2 -->|"是"| H1["转内存/GC 排查"]
    Q2 -->|"否"| H2["top -Hp → nid 十六进制<br/>→ jstack 三连拍对号"]
    Q1 -->|"sy 高"| H3["上下文切换/系统调用<br/>vmstat 看 cs 列"]
    H2 --> Q3{"栈顶特征?"}
    Q3 -->|"正则/序列化/死循环"| H4["定位代码行修复"]
    Q3 -->|"栈一直在变"| H5["async-profiler 火焰图"]
```

```bash
top -Hp $PID                       # ① 最忙线程（首帧无可比基线不可信, 取后续帧）
printf '%x\n' <TID>                # ② TID 转十六进制 nid
jstack $PID | grep -A 30 'nid=0x<hex>'   # ③ 连抓 3 次对号
# ④ 栈一直在变: async-profiler 火焰图 / Arthas thread -n 3
```

**四步定位**：① `top -Hp` 找进程内最忙线程（注意首帧是自进程启动以来的累计平均、无可比基线不可信，要取后续帧的区间值）；② TID 转十六进制 nid；③ jstack 连抓 3 次对号（单帧不可信）；④ 栈一直在变就上火焰图。Arthas `thread -n 3` 是这条链的一键版。

**按栈顶分流速答**：业务方法（正则回溯/JSON 解析）→ 优化代码，嵌套量词正则 `(a+)+b` 是经典灾难回溯；GC 线程 → 转 GC 路径；`Unsafe.compareAndSwap*` → CAS 自旋查锁竞争；`epollWait`/`socketRead0`/`sleep` → 等待线程不耗 CPU，看错线程了。sy 高是上下文切换/系统调用（线程数远超核数、锁竞争频繁阻塞唤醒），锁自旋计 us 不计 sy——这个归因说对是试金石。

### 本节面试题

**Q1：CPU 100% 但 GC 正常，怎么定位？**

答：排除 GC 后「线程 → 方法」两级定位：top -Hp → 十六进制 → jstack 三连拍；方法级用火焰图。常见结论按概率：死循环、正则回溯、序列化热点、日志刷屏、锁自旋。

**Q2：epollWait 的线程占 CPU 高可能吗？**

答：不可能，阻塞等待不耗 CPU；看到这类栈说明取样位置不对，应找 RUNNABLE 且栈在业务代码/GC 的线程。

**Q3：死锁和假死怎么区分排查？**

答：真死锁 jstack 直接输出 deadlock 段；假死（活锁/饥饿/下游无超时）没有死锁段，要看 BLOCKED/WAITING 线程的锁持有链与等待对象——大面积等同一把锁是锁竞争，大面积等网络读是下游问题。预防口径：锁顺序一致、tryLock 超时、所有下游调用设超时。

> 📖 操作版：[handbook 07 · CPU 飙高](https://github.com/regding/java-troubleshooting-handbook/blob/main/07-cpu-hot.md)、[handbook 08 · 线程与锁](https://github.com/regding/java-troubleshooting-handbook/blob/main/08-thread-lock.md)。

---

## 5. 面试官追问应对

| 追问 | 应对要点 |
|------|---------|
| 「你亲手处理过吗？讲个案例」 | 用 STAR 讲一个真实案例：症状数据 → 分流判断 → 定位证据 → 修复与防复发；没有亲历就明说「我参与/复盘过」，不要把社区案例讲成亲历 |
| 「工具都显示正常怎么办？」 | 跳出 JVM 层：网络/DNS/磁盘/宿主机；周期性毛刺靠 JFR 常驻等下一次 |
| 「为什么不用 arthas 直接 watch？」 | 大流量入口 watch 求值开销 × QPS 会放大延迟；限流时段 + 条件过滤，或先火焰图缩小范围 |
| 「dump 会不会把服务打挂？」 | heap dump 默认请求 Full GC、大堆停顿可达分钟级；先摘流量或评估堆大小，磁盘空间与敏感数据合规也要先确认 |
| 「137 就是 OOMKilled 吧？」 | 不是。137 只是 SIGKILL，探针、人为 kill、cgroup 限额都产生 137，先查来源 |
| 「调大堆能不能解决？」 | 泄漏调堆只是推迟 OOM；先分泄漏 vs 容量，容量问题才谈调堆，且要给容量推导依据 |
| 「sy 高是不是锁竞争？」 | 锁自旋计 us；sy 高是上下文切换/系统调用，先看线程数与核数比、阻塞唤醒频率 |
| 「火焰图怎么看？」 | 横轴是采样占比不是时间轴，找宽而平的平顶；底部是调用入口、向上是被调方，热点在平顶不在底部 |
| 「虚拟线程上了还要排查线程吗？」 | 要，且工具不同：jstack 看不到虚拟线程，要用 `jcmd Thread.dump_to_file`；pinning 看 JFR 事件（原理见 [03 章](03-concurrency.md) §9） |

> 📖 案例与参数：[handbook 11 · 生产案例](https://github.com/regding/java-troubleshooting-handbook/blob/main/11-production-cases.md)、[handbook 12 · JVM 参数速查](https://github.com/regding/java-troubleshooting-handbook/blob/main/12-jvm-flags.md)。

---

## 考点速查表

| 考点 | 必会要点 | 易错点 |
|------|---------|--------|
| 排查方法论 | 四步法：保现场 → 定症状 → 缩范围 → 验根因；先无损后有代价 | 一上来就重启，现场全丢 |
| 工具选型 | 趋势看监控，现场 jcmd，热点 profiler，深挖 MAT，JFR 常驻 | 以为 heap dump 无代价（默认请求 FGC）；单帧 jstack 下结论 |
| OOM 分流 | 7 种标准短语，短语即病灶；signal 类崩溃不是 OOM | 把 137 直接当 OOM；以为压缩类空间等 Metaspace 填满才报 |
| 泄漏 vs 容量 | FGC 后不回落 + 两次 dump 单调增长 = 泄漏 | 把有界缓存的水位当泄漏；报「泄漏 Top10」排名 |
| CPU 100% | us/sy 分流 → top -Hp → 十六进制 nid → jstack 三连拍 → 火焰图 | top 首帧无可比基线不可信；以为 epollWait 线程在吃 CPU；锁自旋归 sy |
| 版本基线 | JFR JDK 11 开源、8u262 回灌 JDK 8；default 档常驻、profile 按需 | 把 profile + path-to-gc-roots 写进常驻参数 |

> **📖 深入**：本章是答题框架版；生产事实、命令与案例以姊妹库 [java-troubleshooting-handbook](https://github.com/regding/java-troubleshooting-handbook) 为唯一权威源（方法论 01、OOM 03、泄漏 04、CPU 07、线程锁 08、堆外容器 10、案例 11、参数 12）。

## 来源与版本

- [jcmd 工具手册](https://docs.oracle.com/en/java/javase/21/docs/specs/man/jcmd.html) 及 jstack/jmap/jstat 同系列手册页
- [OpenJDK JEP 索引](https://openjdk.org/jeps/0)：JFR 与 GC 相关 JEP
- 完整排查流程、参数与案例见姊妹库 [java-troubleshooting-handbook](https://github.com/regding/java-troubleshooting-handbook)

> 断言类别说明：本章结论分为四类——**官方事实**（以上列官方文档/发布说明为准）、**源码推导**（基于公开源码阅读，版本差异处已注明）、**生产经验**（量级与阈值为经验值，非官方承诺）、**面试常见说法**（流传口径，已尽量标注与官方事实的出入）。性能数字未注明测试条件者均为量级估算。

---

[⬅️ 上一章](32-emerging-trends.md) · [📖 返回目录](README.md) · [➡️ 下一章](34-security-supply-chain.md)
