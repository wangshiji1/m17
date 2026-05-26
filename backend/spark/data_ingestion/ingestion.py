from pyspark.sql import DataFrame
from pyspark.sql.functions import col, from_json, to_timestamp
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, TimestampType, IntegerType
from config.settings import config

class ContainerDataIngestion:
    def __init__(self, spark):
        self.spark = spark
    
    def read_kafka_stream(self, topic):
        return self.spark.readStream \
            .format("kafka") \
            .option("kafka.bootstrap.servers", config.KAFKA_BOOTSTRAP_SERVERS) \
            .option("subscribe", topic) \
            .option("startingOffsets", "latest") \
            .load()
    
    def read_csv_batch(self, path):
        schema = StructType([
            StructField("container_id", StringType(), True),
            StructField("timestamp", StringType(), True),
            StructField("longitude", DoubleType(), True),
            StructField("latitude", DoubleType(), True),
            StructField("location", StringType(), True),
            StructField("status", StringType(), True),
            StructField("vessel", StringType(), True),
            StructField("route", StringType(), True),
            StructField("terminal", StringType(), True)
        ])
        return self.spark.read.csv(path, schema=schema, header=True)
    
    def read_json_batch(self, path):
        return self.spark.read.json(path)
    
    def read_jdbc(self, url, table, user, password):
        return self.spark.read \
            .format("jdbc") \
            .option("url", url) \
            .option("dbtable", table) \
            .option("user", user) \
            .option("password", password) \
            .load()
    
    def write_to_warehouse(self, df: DataFrame, table_name: str, mode="append"):
        df.write \
            .mode(mode) \
            .format("parquet") \
            .option("path", f"{config.WAREHOUSE_PATH}/{table_name}") \
            .saveAsTable(table_name)
    
    def write_stream_to_warehouse(self, df: DataFrame, table_name: str):
        return df.writeStream \
            .format("parquet") \
            .option("path", f"{config.WAREHOUSE_PATH}/{table_name}") \
            .option("checkpointLocation", f"{config.CHECKPOINT_PATH}/{table_name}") \
            .outputMode("append") \
            .start()