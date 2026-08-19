import os
from dotenv import load_dotenv
import dramatiq
from dramatiq.brokers.redis import RedisBroker

load_dotenv()

redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
broker = RedisBroker(url=redis_url)

dramatiq.set_broker(broker)