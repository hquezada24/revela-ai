import os
from pathlib import Path

import dramatiq
from dramatiq.brokers.redis import RedisBroker
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

from app.core.observability import init_sentry  # noqa: E402

# Init before creating the broker so the worker process reports to Sentry too
init_sentry()

redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
broker = RedisBroker(url=redis_url)

dramatiq.set_broker(broker)