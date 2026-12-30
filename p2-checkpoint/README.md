# 项目二｜断点续训实验台：任意时刻被杀都能接着跑

> 状态：未开始（计划 D3–D4 上午）
> 一句话：用 Qwen2.5-0.5B + LoRA 训练，验证 checkpoint 在 `kill -9`、写盘中断、磁盘写满之后都能完整恢复，并量化保存开销。

## 目标

- 保存完整训练状态：模型 / 优化器 / scheduler / RNG / global_step（`save_total_limit=3`）
- 原子写：先写 `ckpt.tmp/` 再 `os.replace` 到正式目录；启动时自动找最新完整 checkpoint 续训
- 故障注入脚本化：随机时刻 `kill -9`、保存中途 kill、`fallocate` 撑满磁盘
- 度量：单次保存耗时 P95、恢复耗时、每步耗时；对比中断前 loss 曲线
- 优化：同步落盘改后台线程分片写，再测一遍

## 交付物

- [ ] `train.py`（支持 `--resume_from_checkpoint` 自动续训）
- [ ] `fault_inject.sh`
- [ ] loss 对比曲线 + 耗时 CSV
- [ ] `Runbook.md`：完整性校验、5 类恢复失败定位、回滚到上一 checkpoint

## 复盘（结束时填）

- **目标**：
- **做法**：
- **数据**：（单次保存耗时、恢复耗时、loss 偏差，实测值）
- **坑**：
- **如果重来**：
