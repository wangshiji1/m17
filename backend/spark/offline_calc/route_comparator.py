from pyspark.sql import DataFrame, Window
from pyspark.sql.functions import col, lag, unix_timestamp, when, sum as _sum, avg, max as _max, min as _min, count, first, last, desc, asc, collect_list, struct, date_format
from pyspark.sql.types import DoubleType, IntegerType, StringType

class RouteComparator:
    def __init__(self, spark):
        self.spark = spark
    
    def get_route_comparison_metrics(self, df: DataFrame) -> DataFrame:
        window_spec = Window.partitionBy("container_id").orderBy("timestamp")
        
        df_with_lag = df.withColumn("prev_location", lag("location", 1).over(window_spec)) \
            .withColumn("prev_timestamp", lag("timestamp", 1).over(window_spec))
        
        yard_stays = df_with_lag.filter(
            (col("location").like("%YARD%") | col("location").like("%堆场%"))
        ).withColumn("stay_duration",
            when(col("prev_timestamp").isNotNull(),
                 (unix_timestamp("timestamp") - unix_timestamp("prev_timestamp")) / 3600
                 ).otherwise(0)
        )
        
        gate_events = df_with_lag.filter(
            col("location").like("%GATE%") | 
            col("location").like("%闸口%") |
            col("location").like("%入口%") |
            col("location").like("%出口%")
        ).withColumn("pass_duration",
            when(col("prev_timestamp").isNotNull(),
                 unix_timestamp("timestamp") - unix_timestamp("prev_timestamp")
                 ).otherwise(0)
        )
        
        route_stays = yard_stays.groupBy("route", "terminal").agg(
            avg("stay_duration").alias("avg_yard_stay_hours"),
            _max("stay_duration").alias("max_yard_stay_hours"),
            count("*").alias("yard_stay_count")
        )
        
        route_gate = gate_events.groupBy("route", "terminal").agg(
            avg("pass_duration").alias("avg_gate_pass_seconds"),
            _max("pass_duration").alias("max_gate_pass_seconds"),
            count("*").alias("gate_pass_count")
        )
        
        route_summary = df.groupBy("route", "terminal").agg(
            countDistinct("container_id").alias("container_count"),
            count("*").alias("total_events"),
            avg(
                when(col("timestamp").isNotNull(),
                     (unix_timestamp(last("timestamp").over(
                         Window.partitionBy("container_id").orderBy("timestamp").rowsBetween(
                             Window.unboundedPreceding, Window.unboundedFollowing
                         )
                     )) - unix_timestamp(first("timestamp").over(
                         Window.partitionBy("container_id").orderBy("timestamp").rowsBetween(
                             Window.unboundedPreceding, Window.unboundedFollowing
                         )
                     ))) / 3600
                ).otherwise(0)
            ).alias("avg_total_cycle_hours")
        )
        
        from pyspark.sql.functions import countDistinct
        
        route_summary = df.groupBy("route", "terminal").agg(
            countDistinct("container_id").alias("container_count"),
            count("*").alias("total_events")
        )
        
        route_comparison = route_summary.join(route_stays, ["route", "terminal"], "left") \
            .join(route_gate, ["route", "terminal"], "left")
        
        return route_comparison.orderBy("container_count", ascending=False)
    
    def get_route_efficiency_ranking(self, df: DataFrame) -> DataFrame:
        comparison = self.get_route_comparison_metrics(df)
        
        return comparison.withColumn("efficiency_score",
            (col("avg_yard_stay_hours") * 0.4 + 
             col("avg_gate_pass_seconds") / 3600 * 0.3 +
             col("container_count") / 1000 * 0.3
            ).cast(DoubleType())
        ).orderBy("efficiency_score")
    
    def compare_routes_by_terminal(self, df: DataFrame) -> DataFrame:
        comparison = self.get_route_comparison_metrics(df)
        
        return comparison.groupBy("route").agg(
            avg("container_count").alias("avg_container_count"),
            avg("avg_yard_stay_hours").alias("avg_yard_stay_hours"),
            avg("avg_gate_pass_seconds").alias("avg_gate_pass_seconds"),
            countDistinct("terminal").alias("terminal_count"),
            _sum("container_count").alias("total_containers")
        ).orderBy("avg_container_count", ascending=False)
    
    def get_route_daily_trend(self, df: DataFrame) -> DataFrame:
        return df.withColumn("date", date_format("timestamp", "yyyy-MM-dd")) \
            .groupBy("date", "route", "terminal") \
            .agg(
                countDistinct("container_id").alias("container_count"),
                count("*").alias("event_count")
            ) \
            .orderBy("date")
    
    def get_route_hourly_distribution(self, df: DataFrame) -> DataFrame:
        from pyspark.sql.functions import hour
        
        return df.withColumn("hour_of_day", hour("timestamp")) \
            .groupBy("hour_of_day", "route") \
            .agg(
                countDistinct("container_id").alias("container_count"),
                count("*").alias("event_count")
            ) \
            .orderBy("hour_of_day")
    
    def get_route_status_distribution(self, df: DataFrame) -> DataFrame:
        return df.groupBy("route", "status") \
            .agg(
                countDistinct("container_id").alias("container_count"),
                count("*").alias("event_count")
            ) \
            .orderBy("route", "event_count", ascending=False)
    
    def get_route_comparison_for_chart(self, df: DataFrame) -> dict:
        comparison = self.get_route_comparison_metrics(df)
        
        routes_data = comparison.limit(10).collect()
        
        chart_data = {
            "routes": [row["route"] for row in routes_data],
            "container_counts": [row["container_count"] for row in routes_data],
            "avg_yard_stays": [row["avg_yard_stay_hours"] or 0 for row in routes_data],
            "avg_gate_passes": [row["avg_gate_pass_seconds"] or 0 for row in routes_data]
        }
        
        return chart_data
    
    def get_multi_route_comparison(self, df: DataFrame, route_list: list) -> DataFrame:
        comparison = self.get_route_comparison_metrics(df)
        return comparison.filter(col("route").isin(route_list)) \
            .orderBy("container_count", ascending=False)