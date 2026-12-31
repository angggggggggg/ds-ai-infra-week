# 项目一｜k3s + vLLM 推理服务：弹性伸缩与可观测

> 状态：部署已跑通（D1 完成，2026-12-31）；监控 / HPA / 压测待做（D2）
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

## 复盘（结束时填）

- **目标**：
- **做法**：
- **数据**：（P95 TTFT、扩容/缩容耗时，实测值）
- **坑**：
- **如果重来**：
