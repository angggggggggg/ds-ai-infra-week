"""vLLM 压测脚本（Locust）。

被测服务：k3s 里的 vLLM（先在本机做端口转发：kubectl port-forward svc/vllm-api 8000:8000）
运行（无界面压测，导出 CSV 统计）：
  locust -f locustfile.py --headless -u 5  -r 5  -t 60s --csv results/c5
  locust -f locustfile.py --headless -u 10 -r 10 -t 60s --csv results/c10
  locust -f locustfile.py --headless -u 20 -r 20 -t 60s --csv results/c20
  locust -f locustfile.py --headless -u 40 -r 40 -t 60s --csv results/c40
可用环境变量覆盖地址/模型：VLLM_BASE_URL、VLLM_MODEL
"""
import os
import random

from locust import HttpUser, between, task

BASE_URL = os.getenv("VLLM_BASE_URL", "http://localhost:8000")
MODEL = os.getenv("VLLM_MODEL", "ds-r1-1.5b")

PROMPTS = [
    "用一句话解释什么是 Kubernetes。",
    "写一段 100 字左右的杭州介绍。",
    "Python 里 list 和 tuple 的区别是什么？",
    "什么是 GPU 显存？它和内存有什么区别？",
    "给新员工写一条简短的入职欢迎语。",
]


class VllmUser(HttpUser):
    """每个虚拟用户循环发 /v1/chat/completions 请求。"""

    host = BASE_URL
    # 每个请求结束后随机等 0.2~1 秒，模拟真实用户节奏
    wait_time = between(0.2, 1.0)

    @task
    def chat_completions(self):
        payload = {
            "model": MODEL,
            "messages": [{"role": "user", "content": random.choice(PROMPTS)}],
            "max_tokens": 128,
        }
        with self.client.post(
            "/v1/chat/completions",
            json=payload,
            timeout=120,
            catch_response=True,
            name="POST /v1/chat/completions",
        ) as resp:
            if resp.status_code != 200:
                resp.failure(f"HTTP {resp.status_code}: {resp.text[:200]}")
                return
            try:
                body = resp.json()
                if not body.get("choices"):
                    resp.failure("响应里没有 choices")
            except Exception as exc:  # noqa: BLE001
                resp.failure(f"解析响应失败: {exc}")
