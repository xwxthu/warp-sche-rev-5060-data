# 结果文件说明

## 机器可读主索引

`experiment_index.csv` 每行对应一个实验变体或控制项，至少包括：

- `worker`：W129、W141 或 W142。
- `experiment_name`：实验项名称。
- `purpose_measured_object`：测量对象，只描述实验目的，不写调度策略结论。
- `variant`：run-work 中的变体名。
- `patch_field`：目标 control word bits 41..45（byte5 bit1..5）这个 5-bit 子字段的局部标签变化。
- `patch_target`：patch 目标，通常是 `sample0 filler / second instruction`。
- `active_warps`：活跃 warp 集合。
- `trials`：运行次数。
- `timeline_csv`：本归档内原始 CLOCK/timeline CSV 副本。
- `summary_source`：本归档内汇总表副本。
- `key_observed_stats`：从汇总 CSV 抽取的关键观测统计。

## 原始 CLOCK/timeline CSV

`timeline_csv/` 下每个 `_timeline.csv` 都是逐条 CLOCK 读数：

- W129 常规四 warp 变体：8192 条数据行，即 64 trials x 4 warps x 32 samples。
- W141 SMDC03 single-warp 变体：2048 条数据行，即 64 trials x 1 warp x 32 samples。
- W141 SMDC04 四 warp 变体：8192 条数据行。
- W142 常规四 warp 变体：8192 条数据行。
- W142 long256：32768 条数据行，即 256 trials x 4 warps x 32 samples。

`timeline_file_inventory.csv` 记录每个 timeline CSV 的行数。

## 关键汇总表

主汇总目录唯一为 `summaries/canonical/`。不再保留扁平副本或第二套 worker 子目录副本。

- `summaries/canonical/worker-129-paper-method-reproduction/case_evidence_observed.csv`：W129 Figure 4 风格变体的 patch、反汇编、runtime 状态和 timeline 观测汇总。
- `summaries/canonical/worker-129-paper-method-reproduction/yield_effect_summary.csv`：W129 `NoYield=0, Stall=1`、`NoYield=1, Stall=1`、`NoYield=0, Stall=4` 对同 warp I01 返回位置的对照。
- `summaries/canonical/worker-141-same-method-discriminator-execution/eligibility_window_revalidation.csv`：single-warp `I00 -> I01` 窗口复测。
- `summaries/canonical/worker-141-same-method-discriminator-execution/matched_ready_aggregate_summary.csv`：group0 matched-ready timeline readout。
- `summaries/canonical/worker-142-same-method-controls-execution/static_activation_token_control_observed.csv`：活跃集合和 token/prewarm 控制项的观测字段。
- `summaries/canonical/worker-142-same-method-controls-execution/frontend_layout_control_observed.csv`：warm/prewarm/padding/source-layout 控制项的观测字段。
- `summaries/canonical/worker-142-same-method-controls-execution/measurement_reconstruction_control_observed.csv`：CLOCK 差值重构、sample filter、two-filler 形态控制项的观测字段。
- `summaries/canonical/worker-142-same-method-controls-execution/long_run_service_tail_observed.csv`：long256 service share 和 tail metrics 观测字段。
- `summaries/canonical/worker-142-same-method-controls-execution/batch_queue_sidecar_observed.csv`：batch queue sidecar 的运行尝试和测试对象字段。

历史汇总表中若出现 `median_delta_same_warp_i01`、`median_delta_same_first_warp_i01` 或 `same_i01_delta`，它们的含义不是一个独立术语 “median delta”。这里的 `delta` 指 CLOCK 读数差值：对每个 trial，找到第一个被观察到的 warp 的 `I01` CLOCK 采样点，计算它相对该 trial 最早 CLOCK 采样点的 cycle 偏移；再对所有 trials 取中位数。single-warp 实验中，该值严格等于同一 warp 的 `clock(sample=1) - clock(sample=0)`。四 warp 判别实验中，最早 CLOCK 采样点就是 first warp 的 `I00`，因此它可读作 first warp 的 `I00 -> I01` 返回时间。

## 运行日志和 Patch 报告

- `run_logs/*.run.txt`：每个变体的 runtime PASS 行，含 GPU、SM、trials、active_warps、bad_trials、checksum_mismatch 和原始 output CSV 路径。
- `patch_reports/*.patch.json`：每个 patched cubin 的目标 offset、before/after byte5、bits 41..45 子字段值、changed bits 和 patch scope 细节。

## 数据粒度说明

本归档包含每个实验的 per-trial、per-active-warp、per-sample CLOCK 读数。它不包含硬件内部每 cycle issue 事件的直接 trace；所有 issue order 均由 CLOCK 采样值排序得到。对于反汇编无法完整 decode 的 Figure 4(a) raw all-zero 变体，保留 raw timeline 和 patch-scope 事实，并在 README 与 SASS 说明中标出该缺口。

## 非数据文本处理

评审文本、流程判定表和旧报告全文不作为主数据输入，未放入 `summaries/canonical/`。运行脚本中嵌入的流程性 prompt 也未复制进 `code/`。
