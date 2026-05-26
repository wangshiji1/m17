import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    SPARK_MASTER = os.getenv("SPARK_MASTER", "local[*]")
    SPARK_APP_NAME = os.getenv("SPARK_APP_NAME", "ContainerTrajectoryAnalysis")
    
    KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
    KAFKA_TOPIC_CONTAINER = os.getenv("KAFKA_TOPIC_CONTAINER", "container_topic")
    KAFKA_TOPIC_GATE = os.getenv("KAFKA_TOPIC_GATE", "gate_events")
    KAFKA_TOPIC_YARD = os.getenv("KAFKA_TOPIC_YARD", "yard_events")
    
    REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
    REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
    REDIS_DB = int(os.getenv("REDIS_DB", 0))
    
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    MONGO_DB = os.getenv("MONGO_DB", "container_db")
    
    WAREHOUSE_PATH = os.getenv("WAREHOUSE_PATH", "data/warehouse")
    CHECKPOINT_PATH = os.getenv("CHECKPOINT_PATH", "data/checkpoint")
    RAW_DATA_PATH = os.getenv("RAW_DATA_PATH", "data/raw")
    
    API_HOST = os.getenv("API_HOST", "0.0.0.0")
    API_PORT = int(os.getenv("API_PORT", 8000))

config = Config()