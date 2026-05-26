from pyspark.sql import DataFrame, Window
from pyspark.sql.functions import col, lag, lead, unix_timestamp, when, sum as _sum, avg, min as _min, max as _max, count, first, last
from pyspark.sql.types import DoubleType

class TrajectoryTracker:
    def __init__(self, spark):
        self.spark = spark
    
    def track_container_trajectory(self, df: DataFrame) -> DataFrame:
        window_spec = Window.partitionBy("container_id").orderBy("timestamp")
        
        trajectory_df = df.withColumn("prev_location", lag("location", 1).over(window_spec)) \
            .withColumn("prev_timestamp", lag("timestamp", 1).over(window_spec)) \
            .withColumn("next_location", lead("location", 1).over(window_spec)) \
            .withColumn("next_timestamp", lead("timestamp", 1).over(window_spec)) \
            .withColumn("longitude", col("longitude").cast(DoubleType())) \
            .withColumn("latitude", col("latitude").cast(DoubleType()))
        
        return trajectory_df
    
    def get_container_full_path(self, df: DataFrame, container_id: str) -> DataFrame:
        container_df = df.filter(col("container_id") == container_id)
        return self.track_container_trajectory(container_df) \
            .select("timestamp", "location", "longitude", "latitude", "status", "terminal") \
            .orderBy("timestamp")
    
    def get_all_containers_latest_status(self, df: DataFrame) -> DataFrame:
        window_spec = Window.partitionBy("container_id").orderBy(col("timestamp").desc())
        
        return df.withColumn("rank", col("rank").over(window_spec)) \
            .filter(col("rank") == 1) \
            .drop("rank")
    
    def get_containers_in_yard(self, df: DataFrame, yard_location: str) -> DataFrame:
        window_spec = Window.partitionBy("container_id").orderBy(col("timestamp").desc())
        
        latest_df = df.withColumn("rank", col("rank").over(window_spec)) \
            .filter(col("rank") == 1) \
            .drop("rank")
        
        return latest_df.filter(col("location") == yard_location)
    
    def calculate_movement_sequence(self, df: DataFrame) -> DataFrame:
        window_spec = Window.partitionBy("container_id").orderBy("timestamp")
        
        return df.withColumn("movement_id", 
            when(lag("location", 1).over(window_spec) != col("location"), 1)
            .otherwise(0)
        ).withColumn("movement_sequence",
            _sum("movement_id").over(window_spec.rowsBetween(Window.unboundedPreceding, 0))
        )