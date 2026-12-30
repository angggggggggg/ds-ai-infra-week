# 项目四｜AIGC 知识库问答服务：RAG + 压测 + 回滚

> 状态：未开始（计划 D6–D7）
> 一句话：一个能演示、能压测、能回滚的合同 / 制度知识库 RAG 服务，并做两轮性能优化。

## 目标

- 语料：20–50 份公开合同模板 / 规章制度 / 员工手册 PDF，切 500–800 字、overlap 100
- 链路：FastAPI `/ingest`、`/chat`（SSE 流式）、`/healthz`；`bge-small-zh-v1.5` + Chroma；生成调 DeepSeek API（`deepseek-chat`），要求带引用编号；`request_id` 贯穿日志
- 稳定性：Redis 缓存问题答案（记录命中率）、`httpx` 超时 + 指数退避、令牌桶限流、异常降级文案、`SIGTERM` 优雅退出
- 容器化：Dockerfile 多阶段（builder → slim）、`docker-compose.yml`（app / redis / chroma / prometheus / grafana）、`.env.example`、`rollback.sh`
- 压测两轮：Locust 50 用户 5 分钟；第一轮找瓶颈 → 改 `httpx.AsyncClient` 连接池 / 异步化 → 第二轮同条件复测

## 交付物

- [ ] `docker compose up` 可一键复现
- [ ] 两轮压测 CSV + 对比表
- [ ] `优化记录.md`
- [ ] 演示 GIF / 视频 + 架构图（Mermaid）

## 复盘（结束时填）

- **目标**：
- **做法**：
- **数据**：（缓存命中率、镜像体积、QPS、P95，实测值）
- **坑**：
- **如果重来**：
