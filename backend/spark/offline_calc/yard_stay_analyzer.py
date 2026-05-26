from pyspark.sql import DataFrame, Window
from pyspark.sql.functions import col, lag, unix_timestamp, sum as _sum, avg, max as _max, min as _min, count, when, first, last, desc, asc
from pyspark.sql.types import DoubleType, LongType

class YardStayAnalyzer:
    def __init__(self, spark):
        self.spark = spark
    
    def calculate_yard_stay_duration(self, df: DataFrame) -> DataFrame:
        window_spec = Window.partitionBy("container_id").orderBy("timestamp")
        
        df_with_prev = df.withColumn("prev_location", lag("location", 1).over(window_spec)) \
            .withColumn("prev_timestamp", lag("timestamp", 1).over(window_spec))
        
        yard_entries = df_with_prev.filter(
            (col("location").like("%YARD%") | col("location").like("%堆场%")) &
            ((col("prev_location").isNull()) | 
             (~col("prev_location").like("%YARD%") & ~col("prev_location").like("%堆场%")))
        ).withColumnRenamed("timestamp", "entry_time") \
         .withColumnRenamed("location", "yard_location")
        
        yard_exits = df_with_prev.filter(
            ((col("prev_location").like("%YARD%") | col("prev_location").like("%堆场%"))) &
            (~col("location").like("%YARD%") & ~col("location").like("%堆场%"))
        ).withColumnRenamed("timestamp", "exit_time") \
         .withColumnRenamed("prev_location", "yard_location")
        
        yard_stays = yard_entries.alias("entries").join(
            yard_exits.alias("exits"),
            (col("entries.container_id") == col("exits.container_id")) &
            (col("entries.yard_location") == col("exits.yard_location")) &
            (col("entries.entry_time") < col("exits.exit_time")),
            "left"
        ).select(
            col("entries.container_id"),
            col("entries.yard_location"),
            col("entries.entry_time"),
            col("exits.exit_time"),
            col("entries.terminal"),
            col("entries.route")
        )
        
        yard_stays = yard_stays.withColumn(
            "stay_duration_hours",
            (unix_timestamp("exit_time") - unix_timestamp("entry_time")) / 3600
        )
        
        return yard_stays
    
    def get_average_stay_by_yard(self, df: DataFrame) -> DataFrame:
        stay_df = self.calculate_yard_stay_duration(df)
        return stay_df.groupBy("yard_location", "terminal") \
            .agg(
                avg("stay_duration_hours").alias("avg_stay_hours"),
                _max("stay_duration_hours").alias("max_stay_hours"),
                _min("stay_duration_hours").alias("min_stay_hours"),
                count("*").alias("container_count")
            ) \
            .orderBy("avg_stay_hours", ascending=False)
    
    def get_average_stay_by_route(self, df: DataFrame) -> DataFrame:
        stay_df = self.calculate_yard_stay_duration(df)
        return stay_df.groupBy("route") \
            .agg(
                avg("stay_duration_hours").alias("avg_stay_hours"),
                count("*").alias("container_count")
            ) \
            .orderBy("avg_stay_hours", ascending=False)
    
    def get_long_stay_containers(self, df: DataFrame, threshold_hours: float = 72) -> DataFrame:
        stay_df = self.calculate_yard_stay_duration(df)
        return stay_df.filter(col("stay_duration_hours") > threshold_hours) \
            .orderBy("stay_duration_hours", ascending=False)
    
    def get_yard_stay_distribution(self, df: DataFrame) -> DataFrame:
        stay_df = self.calculate_yard_stay_duration(df)
        
        return stay_df.withColumn("stay_range",
            when(col("stay_duration_hours") <= 24, "0-24小时")
            .when(col("stay_duration_hours") <= 48, "24-48小时")
            .when(col("stay_duration_hours") <= 72, "48-72小时")
            .when(col("stay_duration_hours") <= 168, "72-168小时")
            .otherwise("168小时以上")
        ).groupBy("stay_range") \
         .agg(count("*").alias("container_count")) \
         .orderBy("container_count", ascending=False)
    
    def get_stay_trend_by_day(self, df: DataFrame) -> DataFrame:
        stay_df = self.calculate_yard_stay_duration(df)
        
        return stay_df.groupBy(
            col("terminal"),
            col("entry_time").cast("date").alias("entry_date")
        ).agg(
            avg("stay_duration_hours").alias("avg_stay_hours"),
            count("*").alias("container_count")
        ).orderBy("entry_date")