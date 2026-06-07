# 代码索引

## 复制到本归档的关键文件

- `figure4_timeline_probe.worker129.cu`：W129 Figure 4 风格复现 kernel。
- `figure4_timeline_probe.worker141.cu`：W141 same-method discriminator kernel。
- `figure4_controls_probe.worker142.cu`：W142 controls kernel。

运行脚本不复制进本归档，因为脚本内包含流程性 prompt。需要复查构建/运行命令时使用下面的原始路径。

## 原始路径

- W129 source dir: `experiments_fresh/2026-06-03-sm120-warp-scheduler/worker-129-paper-method-reproduction/`
- W129 run script: `experiments_fresh/2026-06-03-sm120-warp-scheduler/worker-129-paper-method-reproduction/run_paper_method_reproduction.sh`
- W129 run-work: `experiments_fresh/2026-06-03-sm120-warp-scheduler/worker-129-paper-method-reproduction/run-work/`
- W129 compact artifacts: `supervisor_logs/2026-06-03-sm120-warp-scheduler/artifacts/worker-129-paper-method-reproduction/`
- W141 source dir: `experiments_fresh/2026-06-03-sm120-warp-scheduler/worker-141-same-method-discriminator-execution/`
- W141 run script: `experiments_fresh/2026-06-03-sm120-warp-scheduler/worker-141-same-method-discriminator-execution/run_smdc00_04.sh`
- W141 run-work: `experiments_fresh/2026-06-03-sm120-warp-scheduler/worker-141-same-method-discriminator-execution/run-work/`
- W141 compact artifacts: `supervisor_logs/2026-06-03-sm120-warp-scheduler/artifacts/worker-141-same-method-discriminator-execution/`
- W142 source dir: `experiments_fresh/2026-06-03-sm120-warp-scheduler/worker-142-same-method-controls-execution/`
- W142 run script: `experiments_fresh/2026-06-03-sm120-warp-scheduler/worker-142-same-method-controls-execution/run_smdc05_08_controls.sh`
- W142 run-work: `experiments_fresh/2026-06-03-sm120-warp-scheduler/worker-142-same-method-controls-execution/run-work/`
- W142 compact artifacts: `supervisor_logs/2026-06-03-sm120-warp-scheduler/artifacts/worker-142-same-method-controls-execution/`

## 构建与运行环境记录

现有 run logs 记录的 GPU 和工具链：

- GPU: `NVIDIA GeForce RTX 5060`
- SM: `sm=120`
- CUDA compiler: W129 summary 记录为 `nvcc V12.8.93`
- Disassembly tools: W129 summary 记录为 `nvdisasm/cuobjdump V12.8.90`
- Driver: W129 summary 记录为 `595.71.05`

本归档没有重新运行硬件实验或这些脚本。
