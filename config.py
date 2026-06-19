import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    EVENTSTORE_GRPC_HOST = os.getenv("EVENTSTORE_GRPC_HOST", "localhost")
    EVENTSTORE_GRPC_PORT = int(os.getenv("EVENTSTORE_GRPC_PORT", "2113"))
    EVENTSTORE_USERNAME = os.getenv("EVENTSTORE_USERNAME", "admin")
    EVENTSTORE_PASSWORD = os.getenv("EVENTSTORE_PASSWORD", "changeit")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
