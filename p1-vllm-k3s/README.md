# 项目一｜k3s + vLLM 推理服务：弹性伸缩与可观测

> 状态：D1 部署、D2 监控 / HPA / 压测 / 故障演练均已完成（2027-01-02）
> 一句话：在本地 k3s 上部署 vLLM（DeepSeek-R1-Distill-Qwen-1.5B），暴露 GPU / 延迟指标，按排队请求数 HPA 扩缩容，并制造一次故障修掉。

## 目标

- k3s 节点 Ready，Pod 能申请到 `nvidia.com/gpu: 1`
- vLLM 以 OpenAI 兼容接口提供服务：`/v1/models`、`/health`、`/metrics`
- `kube-prometheus-stack` + DCGM Exporter 看到 GPU 利用率 / 显存 / TTFT / `vllm:num_requests_waiting`
- Prometheus Adapter 暴露自定义指标，HPA 依据排队数伸缩（min 1 / max 2）
- Locust 分档压测（5→10→20→40 并发），记录每档 P95、吞吐、扩容耗时
- 故障演练：抬高 `gpu-memory-utilization` / `max-model-len` 触发 OOM，定位并修复

## 交付物

- [x] `deploy/`：deployment.yaml、service.yaml
- [x] `monitoring/`：kube-prometheus-stack values、GPU exporter、ServiceMonitor、Grafana 面板 JSON、adapter values、HPA
- [x] `locust/`：locustfile.py + 四档压测 CSV（`results/c5|c10|c20|c40_*.csv`）
- [ ] Grafana 截图 3 张（推理面板、GPU 面板、HPA 曲线）— 手动截图放 `docs/`
- [x] `README.md`：部署步骤 + 监控/HPA/压测 + 排障 10 条

## 部署步骤（D1，已实测）

环境：WSL2 Ubuntu 24.04 + RTX 5070 Laptop（12GB 显存，Blackwell sm_120）+ k3s v1.37.4。

1. **Docker 使用 nvidia 运行时**：`/etc/docker/daemon.json` 写入 `"default-runtime": "nvidia"`，并配 `registry-mirrors`（docker.m.daocloud.io 等）后 `systemctl restart docker`
2. **k3s 改用 Docker 运行时**：`/etc/rancher/k3s/config.yaml` 写 `docker: true`，`systemctl restart k3s`，确认 `kubectl get nodes -o wide` 的 `CONTAINER-RUNTIME` 为 `docker://29.x`
3. **安装 NVIDIA device plugin v0.17.1**（raw.githubusercontent.com 超时，走 jsDelivr）：
   ```bash
   kubectl apply -f https://cdn.jsdelivr.net/gh/NVIDIA/k8s-device-plugin@v0.17.1/deployments/static/nvidia-device-plugin.yml
   ```
   验证：`kubectl describe node | grep -i nvidia` 的 `Capacity` / `Allocatable` 出现 `nvidia.com/gpu: 1`
4. **拉取推理镜像**：`docker pull vllm/vllm-openai:v0.36.0`（约 10GB+，镜像源拉取）
5. **部署**：`kubectl apply -f deploy/deployment.yaml -f deploy/service.yaml`
   - 模型从宿主机 `/home/lh/models` 以 hostPath 只读挂载到容器 `/models`
   - 申请 `nvidia.com/gpu: 1`；`/dev/shm` 挂 emptyDir 2Gi；探针均打 `/health`
6. **端口转发**：`sudo apt-get install -y socat` 后 `kubectl port-forward svc/vllm-api 8000:8000`
7. **验证**：
   ```bash
   curl -s localhost:8000/v1/models
   curl -s localhost:8000/v1/chat/completions -H "Content-Type: application/json" \
     -d '{"model":"ds-r1-1.5b","messages":[{"role":"user","content":"用一句话解释什么是 Kubernetes"}],"max_tokens":64}'
   ```
   返回 `choices[0].message.content` 即服务可用；`kubectl describe node` 中 `nvidia.com/gpu` 变为 `1 (100%)`

## 排障记录（实测踩坑）

1. **Service 名 `vllm` 注入 `VLLM_PORT`，EngineCore 启动失败（最耗时的一个）**
   - 现象：Pod `Running 0/1` → `CrashLoopBackOff`，exit code 1，日志只有 `RuntimeError: Engine core initialization failed. See root cause above.`，但前面没有任何报错。
   - 定位：`kubectl logs -l app=vllm --previous --tail=400 | grep -n -A35 "GPU KV cache"` 才看到真正根因：`ValueError: VLLM_PORT 'tcp://10.43.104.229:8000' appears to be a URI`。
   - 原因：kubelet 会给同命名空间的每个 Service 注入 `<SERVICE大写>_PORT=tcp://<ClusterIP>:<port>`；Service 叫 `vllm` 就注入了 `VLLM_PORT`，与 vLLM 自己用来做引擎内部通信的 `VLLM_PORT` 环境变量重名。手动 `docker run` 能跑、Pod 不能跑，差别就在这里。
   - 修复：Service 改名 `vllm-api`；Pod spec 加 `enableServiceLinks: false` 关闭 Service 环境变量注入。
2. **冷启动慢被 startupProbe 误杀**
   - `torch.compile` + CUDA Graph 捕获首次需要 1–2 分钟，每次重启都是新容器、编译缓存丢失，探针窗口一到就被杀，形成死循环。
   - 修复：`args` 加 `--enforce-eager`（跳过编译与图捕获，几十秒就绪）；`startupProbe` 放宽到 `periodSeconds: 10`、`failureThreshold: 120`。
   - 备选：给 WSL 调大内存（`.wslconfig` 的 `memory=12GB`、`swap=8GB`），16GB 物理内存机器上默认只分到 7.5Gi。
3. **`kubectl port-forward` 报 `socat not found`**
   - kubelet 的端口转发依赖宿主机上的 `socat`，`sudo apt-get install -y socat` 即可。
4. **Docker 拉不到镜像，所有 Pod 卡 `ContainerCreating`**
   - k3s 切到 Docker 运行时后 pause / coredns / traefik 等镜像都要 Docker 自己拉，直连 Docker Hub 超时；在 `daemon.json` 配 `registry-mirrors` 后恢复；`nvcr.io` 不在加速范围，直连可通或走 `m.daocloud.io/nvcr.io/...` 再 `docker tag`。

## 监控、HPA 与压测（D2，已实测）

### 1. 监控栈：kube-prometheus-stack 97.3.1（Helm，本地 chart 包）

- chart 包 997KB，但仓库 `index.yaml` 6.8MB 在本地网络只有 ~2KB/s，`helm repo add` 超时，改为从 GitHub Release 下载 tgz 本地安装。
- values（`monitoring/values-monitoring.yaml`）相对默认值的改动：
  - 关 `alertmanager`；关 `prometheusOperator.admissionWebhooks` 与 `prometheusOperator.tls`（证书生成 Job 用 ghcr.io 镜像拉不到，实验环境不需要 webhook 校验）
  - 关 `kubeEtcd / kubeControllerManager / kubeScheduler / kubeProxy`（k3s 没有这些静态 Pod）
  - Grafana `NodePort 30080`、Prometheus `NodePort 30090`；Prometheus `retention 3d`、内存 limit 1.5Gi
  - `serviceMonitorSelectorNilUsesHelmValues: false` 等三项，让 Prometheus 选中手写的 ServiceMonitor
  - `prometheus-node-exporter.hostRootFsMount.mountPropagation: ""`（WSL 的 `/` 是 private 挂载，默认 HostToContainer 会被 Docker 拒绝）
- 安装：`helm install kps .charts/kube-prometheus-stack-97.3.1.tgz -n monitoring --create-namespace -f monitoring/values-monitoring.yaml`
- 访问：WSL 内 `curl http://localhost:30090/-/ready` 返回 200，但 Windows 浏览器要用 `http://<WSL IP>:30090`（NodePort 在 WSL 里不真正 LISTEN，不会被自动映射到 Windows localhost）；也可 `kubectl port-forward`。

### 2. 指标三层

| 层 | 来源 | 关键指标 |
|---|---|---|
| 推理层 | vLLM `/metrics`（`monitoring/servicemonitor-vllm.yaml`，抓 default 命名空间 `app: vllm` 的 Service） | `vllm:num_requests_waiting`、`vllm:num_requests_running`、`vllm:kv_cache_usage_perc`、`vllm:time_to_first_token_seconds_bucket`、`vllm:e2e_request_latency_seconds_bucket`、`vllm:request_success_total` |
| GPU 硬件层 | `nvidia_gpu_exporter` DaemonSet（`monitoring/gpu-exporter.yaml`，端口 9835） | `nvidia_smi_utilization_gpu_ratio`、`nvidia_smi_memory_used_bytes`、`nvidia_smi_temperature_gpu` |
| 节点 / 集群层 | node-exporter、kube-state-metrics（chart 自带） | CPU / 内存 / 磁盘 / Pod 状态 |

- GPU exporter **不申请 `nvidia.com/gpu`**（否则会占走唯一的卡），用 `NVIDIA_VISIBLE_DEVICES=all` + `NVIDIA_DRIVER_CAPABILITIES=utility` 让容器拿到 NVML 库。
- 实测：vLLM 运行时 `nvidia_smi_memory_used_bytes ≈ 9.4GiB`（≈ 12GB × 0.85）；压测时 GPU 温度 34℃ → 38℃。

### 3. Grafana 面板

`monitoring/grafana-vllm-dashboard.json`（8 个面板：排队/运行请求、KV cache 占用、TTFT P95、端到端 P95、请求速率、GPU 利用率、显存、温度），通过 HTTP API 导入：

```bash
curl -s -X POST -H "Content-Type: application/json" -u admin:admin123 \
  -d @monitoring/grafana-vllm-dashboard.json http://<WSL IP>:30080/api/dashboards/db
```

### 4. prometheus-adapter + HPA

- HPA 不能直接读 Prometheus，需要 adapter 把 `vllm:num_requests_waiting` 翻译成 K8s 自定义指标 `pods/vllm_waiting_requests`（`monitoring/values-adapter.yaml`，chart 5.5.0）。
- HPA（`monitoring/hpa-vllm.yaml`）：`minReplicas 1 / maxReplicas 2`，指标类型 `Pods`，平均排队 > 2 扩容，`scaleDown.stabilizationWindowSeconds: 120`。
- 实测现象：
  - 默认 `--max-num-seqs 256` 时，12 并发请求全部被合进一个 batch，`num_requests_waiting` 恒为 0，HPA 不触发（`ScalingActive True / ReadyForNewScale`）。
  - 临时加 `--max-num-seqs 4` 后 12 并发：`TARGETS 8/2` → 约 15s 后 `REPLICAS 2`，第二个 Pod `Pending`（`0/1 nodes are available: 1 Insufficient nvidia.com/gpu`）→ 负载结束 120s 后缩回 1，Pending Pod 被删除。
  - 结论：对 vLLM 这类批处理服务，用排队数做 HPA 指标必须配合合理的并发上限，否则负载压不上去、永远不触发。

### 5. Locust 分档压测（60s/档，`max_tokens=128`）

```powershell
.venv\Scripts\locust.exe -f locustfile.py --headless -u 40 -r 40 -t 60s --csv results\c40
```

| 并发 | 请求数 | 失败 | 吞吐 req/s | 中位 | P95 | 平均 |
|---|---|---|---|---|---|---|
| 5 | 77 | 0 | 1.28 | 2.2s | 18.6s | 3.28s |
| 10 | 212 | 0 | 3.58 | 2.1s | 2.9s | 2.18s |
| 20 | 385 | 0 | 6.42 | 2.3s | 4.1s | 2.49s |
| 40 | 791 | 0 | 13.19 | 2.3s | 3.3s | 2.38s |

- 0 失败；吞吐从 1.28 线性涨到 13.19 req/s，延迟稳定在 2.1–2.5s，说明 1.5B 模型在 5070 上 batch 能力还有余量。
- 5 并发档 P95 18.6s 是第一条冷请求（生成到 128 token 上限）造成的离群值。

### 6. 故障演练（`kubectl patch` 临时改 args，不改仓库文件）

| 演练 | 改动 | 现象 | 结论 |
|---|---|---|---|
| 显存占比过高 | `--gpu-memory-utilization 0.85 → 0.98` | **没有崩溃**：日志 WARNING `Free memory ... less than desired ... Try adjusting to 0.96`，vLLM 按实际可用显存继续启动，KV cache 仍 206,848 tokens，最终 `1/1` | vLLM 对显存占比过高是降级容忍而非报错 |
| 上下文超模型上限 | `--max-model-len 4096 → 262144` | `CrashLoopBackOff`，exit 1；日志 `pydantic ValidationError for ModelConfig: User-specified max_model_len (262144) is greater than the derived max_model_len (max_position_embeddings=131072.0 ...)` | 校验顺序：先对模型 `config.json` 的 `max_position_embeddings`（131072）校验，再查 KV cache 容量（206,848）；模型上限低于 KV 容量，所以走不到 KV cache 那条报错（除非设 `VLLM_ALLOW_LONG_MAX_MODEL_LEN=1`，会导致位置超限 NaN / 越界） |

定位命令：`kubectl get pods -o wide`、`kubectl logs -l app=vllm --tail=40`、`kubectl describe pod -l app=vllm | tail -15`。

### D2 排障记录（实测踩坑）

1. **helm 装 kps 卡在 pre-install**：`admission-create` Job 镜像 `ghcr.io/jkroepke/kube-webhook-certgen` 拉不到 → 关 `admissionWebhooks.enabled`；随后报缺证书 → 同时关 `prometheusOperator.tls.enabled`。
2. **`registry.k8s.io` 的 kube-state-metrics / prometheus-adapter 镜像 `i/o timeout`**：`docker pull m.daocloud.io/registry.k8s.io/...` + `docker tag` 回原名 + 删 Pod 重建。
3. **node-exporter `CrashLoopBackOff`，Exit Code 128**：`path / is mounted on / but it is not a shared or slave mount` → 父 chart 的键是 `prometheus-node-exporter`（不是 `nodeExporter`），设 `hostRootFsMount.mountPropagation: ""`。
4. **adapter `no such host kps-prometheus.monitoring.svc`**：Prometheus 的 Service 全名是 `kps-kube-prometheus-stack-prometheus`；且 chart 改配置不会自动重启 Pod，需 `kubectl rollout restart deployment/prometheus-adapter -n monitoring`。
5. **`port-forward` 在 Pod 重建后失效**：转发是绑到旧 Pod 的，重新执行即可。
6. **WSL 默认只有 7.5Gi 内存**：`C:\Users\LH\.wslconfig` 写 `[wsl2] memory=12GB swap=8GB` 后 PowerShell `wsl --shutdown` 重开才生效（且 `wsl` 命令只能在 Windows 侧执行）。

## 复盘（结束时填）

- **目标**：在单机 k3s + 单张 12GB 显卡上跑通 vLLM 推理服务的部署、监控、按排队数弹性伸缩与故障演练。
- **做法**：k3s 切 Docker + nvidia 运行时 + device plugin 接入 GPU；vLLM 以 Deployment 部署、hostPath 挂模型、三探针；kube-prometheus-stack + nvidia_gpu_exporter 采三层指标；Grafana 8 面板；prometheus-adapter + HPA（排队 > 2 扩到 2）；Locust 四档压测；两次参数故障演练。
- **数据**：5/10/20/40 并发吞吐 1.28 / 3.58 / 6.42 / 13.19 req/s，P95 18.6s（含冷请求）/ 2.9s / 4.1s / 3.3s，0 失败；HPA 从指标超标到扩副本约 15s（sync period），缩容约 120s 窗口；vLLM 显存占用约 9.4GiB，KV cache 206,848 tokens。
- **坑**：Service 名 `vllm` 注入 `VLLM_PORT` 与 vLLM 自身环境变量冲突（最耗时）；冷启动被 startupProbe 误杀；WSL 挂载传播导致 node-exporter 起不来；国内网络对 ghcr.io / registry.k8s.io / Helm 仓库索引不可达；vLLM 批处理导致默认配置下排队数恒为 0、HPA 不触发。
- **如果重来**：一开始就把 Service 命名避开业务环境变量并加 `enableServiceLinks: false`；给 Pod 挂编译缓存卷、放宽 startupProbe；镜像统一走 DaoCloud 代理；压测前先看 `max-num-seqs` 与 KV cache 容量再定 HPA 指标。
