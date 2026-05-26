from pyspark.sql import DataFrame
from pyspark.sql.functions import col, window, count, avg, sum as _sum, to_timestamp, from_json, split, md5, concat, lit, approx_count_distinct, countDistinct, first, last, max as _max
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, TimestampType
from pyspark.sql.streaming import StreamingQuery
from config.settings import config
import uuid

class RealTimeProcessor:
    def __init__(self, spark):
        self.spark = spark
    
    def deduplicate_stream(self, df: DataFrame, watermark_minutes: int = 30) -> DataFrame:
        df_with_watermark = df.withWatermark("timestamp", f"{watermark_minutes} minutes")
        
        df_with_key = df_with_watermark.withColumn(
            "event_key",
            md5(concat(
                col("container_id").cast("string"),
                col("timestamp").cast("string"),
                col("location").cast("string"),
                col("status").cast("string")
            ))
        )
        
        deduplicated_df = df_with_key.dropDuplicates(["event_key", "timestamp"])
        
        return deduplicated_df.drop("event_key")
    
    def process_container_stream(self, stream_df: DataFrame) -> DataFrame:
        container_schema = StructType([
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
        
        parsed_df = stream_df.select(
            from_json(col("value").cast("string"), container_schema).alias("data")
        ).select("data.*")
        
        parsed_df = parsed_df.withColumn("timestamp", to_timestamp("timestamp"))
        
        parsed_df = self.deduplicate_stream(parsed_df)
        
        return parsed_df
    
    def get_real_time_container_count(self, stream_df: DataFrame):
        deduped_df = self.deduplicate_stream(stream_df, 10)
        windowed_counts = deduped_df \
            .groupBy(
                window(col("timestamp"), "1 minute", "30 seconds"),
                col("terminal")
            ).agg(
                countDistinct("container_id").alias("container_count"),
                count("*").alias("event_count")
            )
        
        return windowed_counts
    
    def get_real_time_location_distribution(self, stream_df: DataFrame):
        deduped_df = self.deduplicate_stream(stream_df, 10)
        location_counts = deduped_df \
            .groupBy(
                window(col("timestamp"), "5 minutes"),
                col("location"),
                col("terminal")
            ).agg(
                countDistinct("container_id").alias("container_count"),
                count("*").alias("event_count")
            )
        
        return location_counts
    
    def get_real_time_route_metrics(self, stream_df: DataFrame):
        deduped_df = self.deduplicate_stream(stream_df, 10)
        route_metrics = deduped_df \
            .groupBy(
                window(col("timestamp"), "10 minutes"),
                col("route"),
                col("terminal")
            ).agg(
                countDistinct("container_id").alias("container_count"),
                count("*").alias("event_count")
            )
        
        return route_metrics
    
    def start_streaming_query(self, df: DataFrame, query_name: str, output_mode: str = "append"):
        return df.writeStream \
            .queryName(query_name) \
            .outputMode(output_mode) \
            .format("memory") \
            .option("checkpointLocation", f"{config.CHECKPOINT_PATH}/{query_name}") \
            .start()
    
    def get_streaming_results(self, query_name: str):
        return self.spark.sql(f"SELECT * FROM {query_name}")
    
    def process_gate_events(self, stream_df: DataFrame) -> DataFrame:
        deduped_df = self.deduplicate_stream(stream_df, 15)
        gate_events = deduped_df.filter(
            col("location").like("%GATE%") | 
            col("location").like("%闸口%") |
            col("location").like("%入口%") |
            col("location").like("%出口%")
        )
        
        gate_metrics = gate_events \
            .groupBy(
                window(col("timestamp"), "5 minutes"),
                col("location"),
                col("terminal")
            ).agg(
                countDistinct("container_id").alias("pass_count"),
                count("*").alias("total_events")
            )
        
        return gate_metrics
    
    def process_yard_events(self, stream_df: DataFrame) -> DataFrame:
        deduped_df = self.deduplicate_stream(stream_df, 30)
        yard_events = deduped_df.filter(
            col("location").like("%YARD%") | 
            col("location").like("%堆场%")
        )
        
        yard_metrics = yard_events \
            .groupBy(
                window(col("timestamp"), "10 minutes"),
                col("location"),
                col("terminal")
            ).agg(
                countDistinct("container_id").alias("yard_activity_count"),
                count("*").alias("total_events")
            )
        
        return yard_metrics