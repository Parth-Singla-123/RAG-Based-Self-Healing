from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import BackgroundTasks, FastAPI
from pydantic import BaseModel
import uvicorn

# Load environment variables from .env before importing modules that use them
env_path = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(env_path)

from ..agent.graph import graph_app


api = FastAPI(title="Self-Healing CI/CD Agent")


class WebhookPayload(BaseModel):
    repository_name: str
    failed_log: str


async def run_agent_task(payload: WebhookPayload):
    initial_state = {
        "repo_path": os.path.abspath('cicd-benchmark'),
        "log_content": payload.failed_log,
        "category": "",
        "fixed_code": "",
        "retrieved_code": "",
        "sandbox_success": False,
        "attempts": 0,
    }

    graph_app.invoke(initial_state)
    print(f"Agent finished repairing repository: {payload.repository_name}")


@api.post("/webhook/github")
async def github_webhook(payload: WebhookPayload, background_tasks: BackgroundTasks):
    background_tasks.add_task(run_agent_task, payload)
    return {"status": "Agent started fixing the bug in the background!"}


@api.get("/health")
def health_check():
    return {"status": "alive"}


if __name__ == "__main__":
    uvicorn.run(api, host="0.0.0.0", port=8000)
