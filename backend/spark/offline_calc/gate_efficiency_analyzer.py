from pyspark.sql import DataFrame, Window
from pyspark.sql.functions import col, lag, unix_timestamp, avg, max as _max, min as _min, count, when, hour, minute, dayofweek, date_format, sum as _sum
from pyspark.sql.types import DoubleType

class GateEfficiencyAnalyzer:
    def __init__(self, spark):
        self.spark = spark
    
    def calculate_gate_pass_time(self, df: DataFrame) -> DataFrame:
        window_spec = Window.partitionBy("container_id").orderBy("timestamp")
        
        df_with_events = df.withColumn("prev_location", lag("location", 1).over(window_spec)) \
            .withColumn("prev_timestamp", lag("timestamp", 1).over(window_spec))
        
        gate_entries = df_with_events.filter(
            col("location").like("%GATE%") | 
            col("location").like("%闸口%") |
            col("location").like("%入口%") |
            col("location").like("%出口%")
        )
        
        pass_events = gate_entries.withColumn("pass_duration_seconds",
            when(col("prev_timestamp").isNotNull(),
                 unix_timestamp("timestamp") - unix_timestamp("prev_timestamp")
                 ).otherwise(None)
        ).withColumn("gate_type",
            when(col("location").like("%入口%") | col("location").like("%IN%"), "入口")
            .when(col("location").like("%出口%") | col("location").like("%OUT%"), "出口")
            .otherwise("闸口")
        )
        
        return pass_events
    
    def get_average_pass_time_by_gate(self, df: DataFrame) -> DataFrame:
        pass_df = self.calculate_gate_pass_time(df)
        
        return pass_df.groupBy("location", "gate_type", "terminal") \
            .agg(
                avg("pass_duration_seconds").alias("avg_pass_seconds"),
                _max("pass_duration_seconds").alias("max_pass_seconds"),
                _min("pass_duration_seconds").alias("min_pass_seconds"),
                count("*").alias("pass_count")
            ) \
            .filter(col("avg_pass_seconds").isNotNull()) \
            .orderBy("avg_pass_seconds", ascending=False)
    
    def get_gate_efficiency_by_hour(self, df: DataFrame) -> DataFrame:
        pass_df = self.calculate_gate_pass_time(df)
        
        return pass_df.withColumn("hour_of_day", hour("timestamp")) \
            .groupBy("hour_of_day", "terminal") \
            .agg(
                avg("pass_duration_seconds").alias("avg_pass_seconds"),
                count("*").alias("pass_count")
            ) \
            .orderBy("hour_of_day")
    
    def get_gate_efficiency_by_day(self, df: DataFrame) -> DataFrame:
        pass_df = self.calculate_gate_pass_time(df)
        
        return pass_df.withColumn("day_of_week", dayofweek("timestamp")) \
            .withColumn("day_name", date_format("timestamp", "EEEE")) \
            .groupBy("day_of_week", "day_name", "terminal") \
            .agg(
                avg("pass_duration_seconds").alias("avg_pass_seconds"),
                count("*").alias("pass_count")
            ) \
            .orderBy("day_of_week")
    
    def get_gate_queue_analysis(self, df: DataFrame) -> DataFrame:
        pass_df = self.calculate_gate_pass_time(df)
        
        return pass_df.withColumn("time_window",
            date_format("timestamp", "yyyy-MM-dd HH:00:00")
        ).groupBy("time_window", "location", "terminal") \
         .agg(
             count("*").alias("pass_count"),
             avg("pass_duration_seconds").alias("avg_pass_seconds")
         ) \
         .orderBy("time_window")
    
    def identify_bottleneck_gates(self, df: DataFrame, threshold_seconds: int = 300) -> DataFrame:
        gate_stats = self.get_average_pass_time_by_gate(df)
        return gate_stats.filter(col("avg_pass_seconds") > threshold_seconds) \
            .orderBy("avg_pass_seconds", ascending=False)
    
    def get_gate_efficiency_trend(self, df: DataFrame) -> DataFrame:
        pass_df = self.calculate_gate_pass_time(df)
        
        return pass_df.withColumn("date", date_format("timestamp", "yyyy-MM-dd")) \
            .groupBy("date", "terminal") \
            .agg(
                avg("pass_duration_seconds").alias("avg_pass_seconds"),
                count("*").alias("total_passes"),
                _sum(when(col("pass_duration_seconds") > 300, 1).otherwise(0)).alias("slow_passes")
            ) \
            .withColumn("slow_pass_rate", col("slow_passes") / col("total_passes")) \
            .orderBy("date")