# RTX5060/SM120 Warp Issue Scheduler 逆向分析报告

日期：2026-06-07

## 结论

本仓库的 RTX5060/SM120 实验数据最支持的 issue scheduler 策略是：

> **Compiler Guided Greedy Then Youngest (CGGTY)**：在 SM subcore 的 eligible warp 集合中，调度器先尝试继续发射上一条刚发射过的 warp；如果这个 warp 因 control bits、front-end 或资源条件暂时不能发射，则选择 eligible warps 中最年轻的 warp。对本实验使用的同 subcore 活跃集合 `0/4/8/12` 而言，“最年轻”表现为最高 warp id：`W12` 优先于 `W8`，再优先于 `W4`，最后是 `W0`。

这不是“永远选择 youngest”。关键限定是 **Greedy first**：只要当前 warp 重新 eligible，scheduler 会回到当前 warp 并形成 burst。Youngest 只是在当前 warp 不 eligible 时作为 fallback 选择规则出现。长期 256-trial 数据显示四个 active warp 的 service share 都是 25%，因此本数据不支持“youngest fallback 必然导致严重长期饥饿”；它支持“短期相位明显偏向年轻 warp，但有限采样流的总服务量均衡”。

## 论文思路

MICRO25 论文的方法是写小型 SASS microbenchmark，用 `CLOCK` 记录 GPU cycle，再根据多个 warp 的 CLOCK 时间线反推 issue scheduler 行为。论文明确把 Figure 4 的多 warp CLOCK timeline 用作推导调度策略的证据（见 [paper.md](../../micro25-nv-paper/paper.md:91) 和 [paper.md](../../micro25-nv-paper/paper.md:94)）。

论文的调度假设分成两层：

1. **Compiler Guided readiness**：control bits 决定某个 warp 的 oldest instruction 是否 ready。论文讨论的关键 control bits 包括 Stall counter、Yield、Dependence counters 和 Dependence mask；如果上一 warp 的 oldest instruction 不 ready，issue logic 才从其他 warp 中选择（[paper.md](../../micro25-nv-paper/paper.md:113)）。
2. **Greedy Then Youngest**：若上一 warp eligible，则 greedy 继续发射同一 warp；否则选择 youngest eligible warp。论文把该策略命名为 CGGTY（[paper.md](../../micro25-nv-paper/paper.md:165)、[paper.md](../../micro25-nv-paper/paper.md:167)）。Figure 4(b)/(c) 通过修改第二条指令的 Stall/Yield，让当前 warp 暂时不 eligible，从而观察 fallback 选择（[paper.md](../../micro25-nv-paper/paper.md:173)）。

本报告沿用这个逻辑：先确认本仓库 patch 的 control bits 确实改变同 warp 的下一条 `CLOCK` 返回窗口，再在多 warp 条件下判断 fallback 是 oldest、round-robin 还是 youngest，最后用控制实验和 long-run 数据检查这个解释是否稳定。

## 控制位编码

本仓库没有直接使用 CUAssembler 手写 SM120 SASS，而是用 CUDA 12.8 生成 cubin 后 patch 指令 control word。patch 报告显示，本实验操作的是目标指令 control word 的 **bits 41..45**，也就是 byte5 的 bit1..5；不是把整个 byte5 改成某个十进制数（[README.zh.md](../../README.zh.md:27)、[methods.zh.md](../../methods/methods.zh.md:25)）。

这些 5 bit 在本实验中的行为可以解释为：

```text
bits 41..44: Stall counter，4-bit，值域 0..15
bit 45: NoYield bit

NoYield = 1  表示不主动 yield，允许 greedy 继续同 warp
NoYield = 0  表示 yield 行为生效，下一周期不能继续 issue 同 warp
```

换句话说，如果沿用论文的 Yield 语义，则本实验中最合理的映射是：

```text
Yield = !NoYield = !bit45
Stall = bits41..44
```

论文只给出 Stall counter 和 Yield 的语义，没有给出 SM120 的 raw bit index。因此 `bit45` 是否被 NVIDIA 官方命名为 Yield 还是 NoYield 不能由论文决定；但从本仓库数据看，它的行为是 active-low Yield，也就是 active-high NoYield。

本报告后续不再使用 `field01`、`field17` 这类文件名标签作为解释术语。归档文件名和 CSV 中保留的这些标签是历史文件命名；正文统一翻译为 `NoYield` 位和 `Stall` 周期数。

| 人可读控制设置 | 5-bit 原始值 | byte5 | nvdisasm 对 F00 的显示 | single-warp `I00->I01` CLOCK 间隔中位数 | 用途 |
| --- | ---: | --- | --- | ---: | --- |
| `NoYield=1, Stall=1` | `10001b` = 17 | `0xe2` | `?trans1` | 5 | 编译器原始控制，greedy baseline |
| `NoYield=0, Stall=1` | `00001b` = 1 | `0xc2` | `?WAIT1_END_GROUP ?BATCH_START` | 6 | 隔离 NoYield/Yield 极性的关键对照 |
| `NoYield=0, Stall=4` | `00100b` = 4 | `0xc8` | `?WAIT4_END_GROUP ?BATCH_START` | 8 | 论文 Figure 4(b) 风格 Stall=4 |
| `NoYield=0, Stall=8` | `01000b` = 8 | `0xd0` | `?WAIT8_END_GROUP ?BATCH_START` | 12 | 拉长当前 warp 不 eligible 窗口 |
| `NoYield=0, Stall=12` | `01100b` = 12 | `0xd8` | `?WAIT12_END_GROUP ?BATCH_START` | 16 | single-warp 窗口复测 |
| `NoYield=0, Stall=0` | `00000b` = 0 | `0xc0` | 部分工具显示 none 或 missing | 见 caveat | Figure 4(a) all-zero 类变体 |

这个 5-bit 区域不包含 Dependence mask，也不包含 read/write dependence counter 字段。那些字段在反汇编中通常以 `&req={...}`、`&wr=...` 形式出现；本实验用于判别调度策略的 `F00` patch 没有改变这些字段。

## 测量程序

统一 kernel 使用 16-warp block。每个 active warp 的 lane 0 执行 32 组 `CLOCK + independent IADD3 filler` 采样序列，其他 lane 或非 active warp 退出。核心形态是：

```text
I00: CS2R.32 ..., SR_CLOCKLO
F00: IADD3 ..., 0x120, ...
I01: CS2R.32 ..., SR_CLOCKLO
F01: IADD3 ..., 0x121, ...
...
```

其中 `I00/I01` 是第 0/1 个可观察 CLOCK 采样点；`F00` 是紧随 `I00` 的独立 `IADD3` filler，也是 Figure 4(b)/(c) 风格实验中被 patch 的“第二条指令”（[methods.zh.md](../../methods/methods.zh.md:5)、[methods.zh.md](../../methods/methods.zh.md:9)）。

关键 SASS 段落如下。编译器原始控制是 `NoYield=1, Stall=1`：

```text
/*00b0*/ CS2R.32 R0, SR_CLOCKLO                              ?WAIT3_END_GROUP;
/*00c0*/ IADD3 R46, PT, PT, R6.reuse, 0x120, RZ              ?trans1;
/*00d0*/ CS2R.32 R19, SR_CLOCKLO                             ?trans1;
```

把 `F00` 改为 `NoYield=0, Stall=1` 后，opcode 和主体不变，但 control annotation 变为：

```text
/*00c0*/ IADD3 R46, PT, PT, R6, 0x120, RZ                    ?WAIT1_END_GROUP ?BATCH_START;
```

把 `F00` 改为 `NoYield=0, Stall=4` 后，control annotation 变为：

```text
/*00c0*/ IADD3 R46, PT, PT, R6, 0x120, RZ                    ?WAIT4_END_GROUP ?BATCH_START;
```

这些片段来自 [key-sass-snippets.zh.md](../../sass/key-sass-snippets.zh.md:9)。W141 的 disassembly summary 记录：patch 后 opcode 和忽略 control annotation 后的指令主体保持一致（[disasm_body_verification.csv](../../results/summaries/canonical/worker-141-same-method-discriminator-execution/disasm_body_verification.csv:2)）。patch scope 也收敛到单个 `F00` control word 子字段，例如 `NoYield=0, Stall=1` 的四 warp 判别实验只改变 bit45，一个 byte offset 是 `0x20cd`（[patch_target_table.csv](../../results/summaries/canonical/worker-141-same-method-discriminator-execution/patch_target_table.csv:7)）。

注意：timeline 是 lane-0 `SR_CLOCKLO` 采样点排序，不是硬件内部逐 cycle issue trace。本报告使用两种相关但不同的时间量：

- **`I00->I01` CLOCK 间隔**：同一个 warp、同一次 trial 中，第 1 个 CLOCK 读数减第 0 个 CLOCK 读数，即 `clock(sample=1) - clock(sample=0)`。每个常规实验重复 64 次，所以会得到 64 个间隔；报告中的“中位数”就是这 64 个间隔排序后的中间值。例如 single-warp `NoYield=0, Stall=4` 的原始 trial 0 中，`I00` 的 clock 是 `2346713120`，`I01` 的 clock 是 `2346713128`，间隔是 8 cycles（[smdc03__single_warp0__field04_timeline.csv](../../results/timeline_csv/worker-141-same-method-discriminator-execution/smdc03__single_warp0__field04_timeline.csv:2)）。
- **`delta_from_trial_min`**：同一次 trial 内，把所有 active warp 的所有 CLOCK 读数中最早的那个设为 0，其他 CLOCK 读数都减去这个最早值。它用于重构多 warp 事件顺序，例如 `W12:I00@delta0 -> W8:I00@delta5` 表示 `W8:I00` 比该 trial 中最早的 CLOCK 采样晚 5 cycles。

旧 CSV 里有一些历史列名包含 `delta`，容易误读。`median_delta_same_warp_i01`、`median_delta_same_first_warp_i01` 或 `same_i01_delta` 都不是一个新概念：它们表示“第一个被观察到的 warp 的 `I01` CLOCK 采样点，相对该 trial 最早 CLOCK 采样点的 cycle 偏移”，再对所有 trials 取中位数。在本报告用于判别策略的四 warp 实验中，最早事件总是该 warp 的 `I00`，所以这个偏移也可读作“第一个 warp 的 `I00->I01` 返回时间”；在 single-warp 实验中它严格等于 `I00->I01` CLOCK 间隔。本报告新增派生表把这个量改名为 `median_first_warp_i00_to_i01_clock_cycles`。

因此，“CLOCK 间隔中位数”不是指某条指令本身执行了多少周期，也不是直接等于硬件 bubble 数；它是从多次重复实验的 `SR_CLOCKLO` 读数差值中取中位数得到的观测量。

## 实验组设计

本仓库不是只做论文 Figure 4 的一份复刻。按目的可分成三层。

第一层是 **Figure 4 风格复刻**。W129 使用与论文类似的四 warp timeline 方法，活跃 warp 是同一 subcore 里的 `0/4/8/12`。它包含：

- Figure 4(a) 风格：把多条 CLOCK 或 CLOCK+filler 的 5-bit 控制子字段设成 `NoYield=0, Stall=0`。
- Figure 4(b) 风格：只把 `F00` 从编译器原始的 `NoYield=1, Stall=1` 改为 `NoYield=0, Stall=4`。
- Figure 4(c) 风格：只把 `F00` 从 `NoYield=1, Stall=1` 改为 `NoYield=0, Stall=1`，用来观察 NoYield/Yield 位的影响。
- 对照：`F00` 保持 `NoYield=1, Stall=1` 不变。

第二层是 **同方法判别实验**。W141 使用同一类 `I00/F00/I01` SASS 形态，但把实验拆成两个更干净的部分：

- single-warp 窗口复测：只有 `W0` 活跃，测不同 `NoYield/Stall` 设置下 `I00 -> I01` 的返回间隔。这个实验不判断 scheduler fallback，只验证 control bits 是否真的改变当前 warp 的 eligible 窗口。
- 四 warp fallback 判别：活跃 warp 仍为 `0/4/8/12`，只 patch `F00` 一个 control 子字段，观察当前 warp 暂时不 eligible 时，下一个被选中的 warp 是 oldest、round-robin 还是 youngest。

第三层是 **控制实验**。W142 不改变核心判别逻辑，而是检查替代解释：

- active-set 平移：把活跃集合从 `0/4/8/12` 平移到 `1/5/9/13`、`2/6/10/14`、`3/7/11/15`，排除 `W12` 是固定特殊 warp 的解释。
- 显式 mask / source shape：改变源代码里选择 active warp 的形态，评估入口相位和 front-end 形态是否会扰动 first-warp。
- warm repeat、prewarm、padding：检查 warm-up、预取和布局变化是否改变主判别结论。
- two-filler 和 CLOCK 差值重构：检查测量重构方式是否制造了 first4 顺序。
- long-run 256 trials：检查 youngest fallback 是否导致长期 service share 失衡。

我新增的可复现分析脚本位于 [analyze_timelines.py](../scripts/analyze_timelines.py:1)，运行：

```bash
python3 analysis-2026-06-07-rtx5060-warp-scheduler/scripts/analyze_timelines.py
```

输出包括 [focused_policy_evidence.csv](../derived/focused_policy_evidence.csv:1)、[key_raw_csv_rows.csv](../derived/key_raw_csv_rows.csv:1) 和 [candidate_policy_matrix.csv](../derived/candidate_policy_matrix.csv:1)。

## 观测 1：NoYield 位极性

隔离 NoYield/Yield 极性的关键对照是：

```text
NoYield=1, Stall=1  vs  NoYield=0, Stall=1
```

这两种设置的 Stall 低 4 位相同，都是 1，只差 bit45。W129 复刻结果显示：

| 控制设置 | 改变的 bit | first4 | `I00->I01` CLOCK 间隔中位数 | 解释 |
| --- | --- | --- | ---: | --- |
| `NoYield=1, Stall=1` | none | `W12:I00 W8:I00 W12:I01 W12:I02` | 7 | 允许 greedy 回到 W12 |
| `NoYield=0, Stall=1` | bit45 | `W12:I00 W8:I00 W4:I00 W12:I01` | 11 | 下一周期不允许同 warp，额外让 W4 抢在 W12:I01 前 |

原始表见 [yield_effect_summary.csv](../../results/summaries/canonical/worker-129-paper-method-reproduction/yield_effect_summary.csv:1)。这说明 bit45=0 时表现为论文所说的 Yield 行为；bit45=1 时表现为 NoYield。因此本文把 bit45 命名为 `NoYield` 位。

single-warp 数据也支持这个极性：`NoYield=1, Stall=1` 的 `I00->I01` CLOCK 间隔中位数是 5；`NoYield=0, Stall=1` 是 6，多 1 cycle。论文说若 Yield 生效而没有其他 ready warp，会产生一个 bubble；这个现象与 single-warp +1 cycle 一致（[eligibility_window_revalidation.csv](../../results/summaries/canonical/worker-141-same-method-discriminator-execution/eligibility_window_revalidation.csv:2)）。

## 观测 2：Stall counter 改变 eligible 窗口

W141 single-warp 窗口复测只让 `W0` 活跃，测 `F00` 的 control 设置怎样改变同 warp `I00 -> I01` 的返回时间：

| 控制设置 | nvdisasm | `I00->I01` CLOCK 间隔中位数 |
| --- | --- | ---: |
| `NoYield=1, Stall=1` | `?trans1` | 5 |
| `NoYield=0, Stall=1` | `?WAIT1` | 6 |
| `NoYield=0, Stall=4` | `?WAIT4` | 8 |
| `NoYield=0, Stall=8` | `?WAIT8` | 12 |
| `NoYield=0, Stall=12` | `?WAIT12` | 16 |

原始 summary 见 [eligibility_window_revalidation.csv](../../results/summaries/canonical/worker-141-same-method-discriminator-execution/eligibility_window_revalidation.csv:2)，patch 和反汇编对照见 [patch_target_table.csv](../../results/summaries/canonical/worker-141-same-method-discriminator-execution/patch_target_table.csv:2) 与 [disasm_body_verification.csv](../../results/summaries/canonical/worker-141-same-method-discriminator-execution/disasm_body_verification.csv:2)。

这一步的意义是校准工具：这些 control 设置确实在改变当前 warp 何时重新 eligible，而不是在改普通算术指令语义、寄存器、opcode 或 dependence mask。后续多 warp 实验用这个控制旋钮制造“当前 warp 暂时不可发射”的窗口。

## 观测 3：Greedy 存在

在四 warp `0/4/8/12` 条件下，如果 `F00` 保持编译器原始控制 `NoYield=1, Stall=1`，dominant first4 是：

```text
W12:I00 W8:I00 W12:I01 W12:I02
```

64/64 trials 都从 `W12` 开始，`W12:I01` 的秩次中位数是第 3 个可观察事件，只有 1 个其他 warp 的 `I00` 在它之前（[focused_policy_evidence.csv](../derived/focused_policy_evidence.csv:5)）。trial 0 的原始重构事件显示：

```text
W12:I00@delta0 -> W8:I00@delta5 -> W12:I01@delta7 -> W12:I02@delta9
```

对应原始 CSV 行号记录在 [key_raw_csv_rows.csv](../derived/key_raw_csv_rows.csv:38)。

这说明一旦 `W12` 的下一条指令重新 eligible，scheduler 不是继续扫描其他 older warp，而是回到刚发射过的 `W12` 并 greedy 连跑。`dominant_first8` 中 `W12:I01..I06` 连续出现，`max_burst_by_warp` 可达 31（[focused_policy_evidence.csv](../derived/focused_policy_evidence.csv:5)）。这直接反驳“每次都单纯选择 youngest”的模型。

## 观测 4：fallback 是 Youngest

区分 Oldest/GTO、round-robin 和 Youngest 的关键，是当前 warp 被 control bits 暂时挡住后，scheduler 选择哪个其他 ready warp。

当 `F00` 设为 `NoYield=0, Stall=1` 时，trial 0 前四个事件是：

```text
W12:I00 delta=0
W8:I00  delta=5
W4:I00  delta=10
W12:I01 delta=11
```

这些事件来自原始 timeline CSV，重构 rank 与原始行号见 [key_raw_csv_rows.csv](../derived/key_raw_csv_rows.csv:62)。聚合结果显示 64/64 trials 都是：

```text
W12:I00 W8:I00 W4:I00 W12:I01
```

当 `F00` 设为 `NoYield=0, Stall=4`，first4 仍是：

```text
W12:I00 W8:I00 W4:I00 W12:I01
```

当 `F00` 设为 `NoYield=0, Stall=8`，当前 warp 不 eligible 的窗口更长，first5 变为：

```text
W12:I00 W8:I00 W4:I00 W0:I00 W12:I01
```

对应聚合结果见 [focused_policy_evidence.csv](../derived/focused_policy_evidence.csv:14)，`Stall=8` 的原始 trial 0 排名见 [key_raw_csv_rows.csv](../derived/key_raw_csv_rows.csv:86)。

这组结果对候选策略的含义很直接：

- 如果是 **oldest/GTO fallback**，`W12` 暂时不 eligible 后，在 `W0/W4/W8` 都 ready 的情况下应先选 `W0`，但观测是 `W8`，随后 `W4`。
- 如果是 **round-robin fallback**，不应在 64/64 trials 中稳定表现为 `12 -> 8 -> 4 -> 0` 的年龄降序。
- 如果是 **youngest fallback**，`W12` 不 eligible 后选择剩余 ready 中最年轻的 `W8`；窗口仍未结束时再选 `W4`；`Stall=8` 窗口足够长时再选 `W0`。这正好匹配观测。

候选策略矩阵见 [candidate_policy_matrix.csv](../derived/candidate_policy_matrix.csv:2)。

## 观测 5：控制实验排除替代解释

W142 的 active-set 平移控制把活跃集合分别设为：

| 活跃 warp 集合 | dominant first warp | dominant first4 |
| --- | ---: | --- |
| `0/4/8/12` | `W12` | `W12:I00 W8:I00 W4:I00 W12:I01` |
| `1/5/9/13` | `W13` | `W13:I00 W9:I00 W5:I00 W13:I01` |
| `2/6/10/14` | `W14` | `W14:I00 W10:I00 W6:I00 W14:I01` |
| `3/7/11/15` | `W15` | `W15:I00 W11:I00 W7:I00 W15:I01` |

四组都是 64/64 trials 稳定从集合中最高 warp id 开始，并在 first4 中表现为最高、次高、再次高、回到最高的模式（[focused_policy_evidence.csv](../derived/focused_policy_evidence.csv:22)）。这说明观察到的 `W12` 不是固定特殊 warp，而是“同 subcore 活跃集合中最年轻 warp”的实例。

frontend/layout controls 也没有改变主结论：cold base、warm repeat、prewarm8、padding source layout 都保持 `W12:I00 W8:I00 W4:I00 W12:I01` 和相同 gap 结构（[frontend_layout_control_observed.csv](../../results/summaries/canonical/worker-142-same-method-controls-execution/frontend_layout_control_observed.csv:2)）。

显式 mask/source-shape 变体显示入口相位会扰动 first-warp 统计，例如某些 mask 形态下 first-warp counts 分散（[focused_policy_evidence.csv](../derived/focused_policy_evidence.csv:18)）。因此这些变体主要作为“front-end/入口形态会影响相位”的控制证据，而不是主判据。主判据仍是同一 SASS 形态、只改 `F00` control 子字段的 W141/W142 group-mode 实验。

## 观测 6：Youngest 的进度不均是阶段性的

你对 Youngest 的疑虑是合理的：如果调度器总是 youngest，older warp 可能被严重压制。但本数据支持的是 **Greedy Then Youngest**，而且 long-run 显示长期服务份额没有偏斜。

long-run 使用 `NoYield=0, Stall=1`，共 256 trials。它仍然 256/256 次从 `W12` 开始，dominant first4 仍是：

```text
W12:I00 W8:I00 W4:I00 W12:I01
```

trial 0 的原始事件见 [key_raw_csv_rows.csv](../derived/key_raw_csv_rows.csv:158)。但是服务统计是：

| warp | service_count | service_share | max_burst |
| ---: | ---: | ---: | ---: |
| 0 | 8192 | 0.25 | 31 |
| 4 | 8192 | 0.25 | 31 |
| 8 | 8192 | 0.25 | 31 |
| 12 | 8192 | 0.25 | 31 |

原始 long-run service/tail 表见 [long_run_service_tail_observed.csv](../../results/summaries/canonical/worker-142-same-method-controls-execution/long_run_service_tail_observed.csv:2)。同一个表也显示相位差确实存在：`W12` 到达若干里程碑采样点的秩次中位数是 `9/17/25/33`，而 `W0` 是 `103/111/119/127`。这意味着 CGGTY 会造成明显的短期 progress skew，但该实验的有限 32-sample 序列最终让每个 active warp 都完成相同数量的 CLOCK events。

因此，数据并不支持“youngest fallback 导致本实验中 warp 服务份额严重不均”；它支持“youngest fallback + greedy burst 导致明显相位不均，但总服务量在 finite stream 中均衡”。

## Figure 4(a) All-Zero Caveat

W129 的 all-zero 类变体把多个 CLOCK 或 CLOCK+filler 的 5-bit 控制子字段设为 `NoYield=0, Stall=0`。它观察到：

```text
W0:I00 W4:I00 W8:I00 W12:I00
```

并且 `max_burst_by_warp=1`、整条 trial 内最早到最晚 CLOCK 采样点的跨度很大（[focused_policy_evidence.csv](../derived/focused_policy_evidence.csv:3)）。这和论文 Figure 4(a) 中“all Stall counters, Dependence masks and Yield bits are set to zero 后 youngest 起步并受 I-cache miss/front-end 影响”的叙述不完全等价。

我不把这个变体作为反驳 CGGTY 的核心证据，原因有三点：

1. 本仓库是 CUDA 12.8 生成 cubin 后 patch control word 子字段，不是论文的 CUAssembler 手写 SASS 路线（[methods.zh.md](../../methods/methods.zh.md:21)）。
2. raw all-zero 变体的 patched IADD3 filler 不能被 CUDA 12.8 完整反汇编，opcode/body 等价不能闭合（[README.zh.md](../../README.zh.md:45)、[key-sass-snippets.zh.md](../../sass/key-sass-snippets.zh.md:80)）。
3. all-zero 同时改变大量 CLOCK/filler control slots，导致所有 warp 的采样窗口形态变化；它更像一个“control bits 极端设置改变整体 eligibility/front-end 行为”的 caveat，而不是对 fallback policy 的干净判别。

真正干净的判别来自 W141/W142：只改 `F00` 的 `NoYield/Stall` 子字段，SASS body 保持一致，且四 warp fallback 结果在同一方法边界内稳定复现。

## 最可能的硬件策略

综合以上证据，RTX5060/SM120 subcore issue scheduler 最可能是：

```text
eligible(warp) =
    instruction buffer / front-end has a valid oldest instruction
    and compiler-guided control conditions allow issue
    and required issue-stage resources are available

if last_issued_warp is eligible:
    issue(last_issued_warp)        # Greedy
else:
    issue(youngest eligible warp)  # Then Youngest

if no warp is eligible:
    issue bubble
```

这里的 “Compiler Guided” 不是装饰语：本仓库的 patch 显示 `bits41..44 = Stall counter`、`bit45 = NoYield` 这一组 control bits 会直接改变 `I00 -> I01` eligibility 窗口。scheduler 看到的是 ready/eligible 集合，而不是抽象地在所有 resident warps 中盲选。

最终判断：**本数据证实并补充 MICRO25 的 CGGTY 结论；没有证伪 CGGTY。补充点是，RTX5060/SM120 上 youngest fallback 造成的是短期相位偏置和 burst，而 long-run service share 仍然均衡，因此“Youngest 必然导致严重长期进度不均”的担忧不被该数据支持。**
