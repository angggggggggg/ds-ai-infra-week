# ds-ai-infra-week

一周内完成的 4 个 AI 基础设施实验项目（本地 RTX 5070 Laptop 12GB + WSL2；按需补租 2×RTX 4090）。

| 项目 | 内容 | 关键点 | 状态 |
|---|---|---|---|
| [p1-vllm-k3s](p1-vllm-k3s/README.md) | k3s + vLLM 推理服务 | HPA 按排队数扩缩容、Prometheus/Grafana 可观测、OOM 故障演练 | 未开始 |
| [p2-checkpoint](p2-checkpoint/README.md) | 断点续训实验台 | 原子写 checkpoint、kill -9 / 写满盘注入、恢复耗时度量 | 未开始 |
| [p3-gpu-node](p3-gpu-node/README.md) | GPU 节点巡检与自愈 | pynvml 采集、8 条告警、cordon/drain 自愈、3 份 RCA | 未开始 |
| [p4-rag-ops](p4-rag-ops/README.md) | AIGC 知识库问答服务 | FastAPI + Chroma + DeepSeek API、Redis 缓存、两轮压测优化 | 未开始 |

## 环境

- Windows 11 + WSL2 Ubuntu 26.04：Docker、NVIDIA Container Toolkit、k3s v1.37、vLLM 0.36
- Windows：Python 3.12、uv、PyTorch 2.10+cu128、helm、gh

## 进度记录约定

每天结束前 commit 一次；每个项目 README 末尾的「复盘」按 5 行填写：目标 / 做法 / 数据 / 坑 / 如果重来。
