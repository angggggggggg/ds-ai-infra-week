# 项目一｜k3s + vLLM 推理服务：弹性伸缩与可观测

> 状态：未开始（计划 D1–D2）
> 一句话：在本地 k3s 上部署 vLLM（DeepSeek-R1-Distill-Qwen-1.5B），暴露 GPU / 延迟指标，按排队请求数 HPA 扩缩容，并制造一次故障修掉。

## 目标

- k3s 节点 Ready，Pod 能申请到 `nvidia.com/gpu: 1`
- vLLM 以 OpenAI 兼容接口提供服务：`/v1/models`、`/health`、`/metrics`
- `kube-prometheus-stack` + DCGM Exporter 看到 GPU 利用率 / 显存 / TTFT / `vllm:num_requests_waiting`
- Prometheus Adapter 暴露自定义指标，HPA 依据排队数伸缩（min 1 / max 2）
- Locust 分档压测（5→10→20→40 并发），记录每档 P95、吞吐、扩容耗时
- 故障演练：抬高 `gpu-memory-utilization` / `max-model-len` 触发 OOM，定位并修复

## 交付物

- [ ] `deploy/`：deployment.yaml、service.yaml、helm values
- [ ] `locust/`：locustfile.py + 两轮压测 CSV
- [ ] Grafana 截图 3 张（推理面板、GPU 面板、HPA 曲线）
- [ ] `README.md`：部署步骤 + 排障 3 条

## 复盘（结束时填）

- **目标**：
- **做法**：
- **数据**：（P95 TTFT、扩容/缩容耗时，实测值）
- **坑**：
- **如果重来**：
