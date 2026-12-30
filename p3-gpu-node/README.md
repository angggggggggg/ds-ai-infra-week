# 项目三｜GPU 节点巡检与自愈：把「训练变慢了」变成可定位的告警

> 状态：未开始（计划 D4 下午–D5）
> 一句话：采集 GPU 指标 → Prometheus 告警 → 自动 cordon/drain 驱逐异常节点 → 写出带时间线的 RCA。

## 目标

- 采集器：`pynvml` / `nvidia-smi` 抓利用率、显存、温度、功耗、ECC / XID；FastAPI 暴露 `/metrics`（Prometheus 文本格式）
- 部署：`supervisord` / systemd 守护 + 自动重启；Prometheus 抓取 + Node Exporter
- 8 条告警规则：掉卡、温度 >85℃ 持续 2m、ECC 增长、显存 >95%、磁盘 >85%、利用率异常、节点 NotReady、Pod 重启 >3
- 自愈脚本：`kubectl cordon` → `drain` → 异常 Pod 重建；写 `audit.jsonl`；`--undo` 恢复
- 三类演练：显存写满、磁盘写满、带宽打满；每类一份 RCA（现象 → 假设 → 验证 → 根因 → 修复 → 防复发）

## 交付物

- [ ] `collector/`（Python 采集器 + 守护配置）
- [ ] `rules.yaml`（告警规则）
- [ ] `selfheal.sh`（含 `--undo`）
- [ ] Grafana 截图
- [ ] `RCA-mem.md`、`RCA-disk.md`、`RCA-bandwidth.md`

## 复盘（结束时填）

- **目标**：
- **做法**：
- **数据**：（定位耗时实测值）
- **坑**：
- **如果重来**：
