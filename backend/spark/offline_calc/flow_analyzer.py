from pyspark.sql import DataFrame, Window
from pyspark.sql.functions import col, collect_list, concat_ws, lag, when, count, first, last, sort_array, struct
from pyspark.sql.types import ArrayType, StringType, DoubleType, TimestampType

class FlowAnalyzer:
    def __init__(self, spark):
        self.spark = spark
    
    def analyze_container_flow(self, df: DataFrame) -> DataFrame:
        window_spec = Window.partitionBy("container_id").orderBy("timestamp")
        
        flow_df = df.withColumn("location_sequence",
            collect_list(struct("timestamp", "location", "status")).over(window_spec)
        )
        
        latest_flow = flow_df.groupBy("container_id", "terminal", "route").agg(
            collect_list(struct("timestamp", "location", "status", "longitude", "latitude")).alias("full_path"),
            first("timestamp").alias("first_seen"),
            last("timestamp").alias("last_seen"),
            count("*").alias("total_events")
        )
        
        return latest_flow
    
    def get_flow_patterns(self, df: DataFrame) -> DataFrame:
        flow_df = self.analyze_container_flow(df)
        
        flow_df = flow_df.withColumn("path_locations",
            concat_ws(" -> ", col("full_path.location"))
        )
        
        return flow_df.groupBy("path_locations", "terminal") \
            .agg(
                count("*").alias("container_count"),
                first("route").alias("route")
            ) \
            .orderBy("container_count", ascending=False)
    
    def get_terminal_transfer_analysis(self, df: DataFrame) -> DataFrame:
        window_spec = Window.partitionBy("container_id").orderBy("timestamp")
        
        transfers = df.withColumn("prev_terminal", lag("terminal", 1).over(window_spec)) \
            .filter(col("prev_terminal").isNotNull() & (col("prev_terminal") != col("terminal")))
        
        return transfers.groupBy("prev_terminal", "terminal") \
            .agg(count("*").alias("transfer_count")) \
            .orderBy("transfer_count", ascending=False)
    
    def get_route_efficiency_analysis(self, df: DataFrame) -> DataFrame:
        flow_df = self.analyze_container_flow(df)
        
        flow_df = flow_df.withColumn("total_duration_hours",
            (col("last_seen").cast("long") - col("first_seen").cast("long")) / 3600
        )
        
        return flow_df.groupBy("route", "terminal") \
            .agg(
                count("*").alias("container_count"),
                avg("total_duration_hours").alias("avg_cycle_hours"),
                avg("total_events").alias("avg_events_count")
            ) \
            .orderBy("avg_cycle_hours")
    
    def get_bottleneck_analysis(self, df: DataFrame) -> DataFrame:
        from pyspark.sql.functions import col, when, sum as _sum, window
        
        location_counts = df.groupBy(
            window("timestamp", "1 hour").alias("time_window"),
            "location",
            "terminal"
        ).agg(count("*").alias("container_count"))
        
        avg_counts = location_counts.groupBy("location", "terminal") \
            .agg(avg("container_count").alias("avg_count"))
        
        return location_counts.join(avg_counts, ["location", "terminal"]) \
            .filter(col("container_count") > col("avg_count") * 1.5) \
            .select("time_window", "location", "terminal", "container_count", "avg_count") \
            .orderBy("container_count", ascending=False)
    
    def get_flow_statistics(self, df: DataFrame) -> DataFrame:
        from pyspark.sql.functions import countDistinct
        
        return df.agg(
            countDistinct("container_id").alias("total_containers"),
            countDistinct("terminal").alias("total_terminals"),
            countDistinct("route").alias("total_routes"),
            countDistinct("location").alias("total_locations"),
            count("*").alias("total_events")
        )