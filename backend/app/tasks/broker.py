import os
from pathlib import Path

import dramatiq
from dramatiq.brokers.redis import RedisBroker
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
broker = RedisBroker(url=redis_url)

dramatiq.set_broker(broker)