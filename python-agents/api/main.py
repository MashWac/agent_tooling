from fastapi import FastAPI
from api.routes import parent, topics, tasks
from utils.logger import setup_logging

setup_logging()

app = FastAPI(title="Antigravity Agent API")

app.include_router(parent.router, prefix="/agent/parent")
app.include_router(topics.router, prefix="/agent/topics")
app.include_router(tasks.router, prefix="/agent/tasks")
