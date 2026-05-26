from pyspark.sql import DataFrame, Window
from pyspark.sql.functions import col, lag, unix_timestamp, when, sum as _sum, avg, max as _max, min as _min, count, first, last, desc, asc, collect_list, struct, date_format, lit, concat_ws
from pyspark.sql.types import DoubleType, IntegerType, StringType, ArrayType

class DataDrillDown:
    def __init__(self, spark):
        self.spark = spark
    
    def get_terminal_overview(self, df: DataFrame) -> DataFrame:
        return df.groupBy("terminal").agg(
            countDistinct("container_id").alias("container_count"),
            count("*").alias("total_events"),
            countDistinct("route").alias("route_count"),
            countDistinct("location").alias("location_count")
        ).orderBy("container_count", ascending=False)
    
    def get_terminal_yard_breakdown(self, df: DataFrame, terminal: str) -> DataFrame:
        terminal_df = df.filter(col("terminal") == terminal)
        
        yard_data = terminal_df.filter(
            col("location").like("%YARD%") | col("location").like("%堆场%")
        )
        
        window_spec = Window.partitionBy("container_id").orderBy("timestamp")
        
        yard_with_duration = yard_data.withColumn("prev_timestamp", 
            lag("timestamp", 1).over(window_spec)
        ).withColumn("stay_duration",
            when(col("prev_timestamp").isNotNull(),
                 (unix_timestamp("timestamp") - unix_timestamp("prev_timestamp")) / 3600
                 ).otherwise(0)
        )
        
        return yard_with_duration.groupBy("location").agg(
            countDistinct("container_id").alias("container_count"),
            avg("stay_duration").alias("avg_stay_hours"),
            _max("stay_duration").alias("max_stay_hours"),
            count("*").alias("total_events")
        ).orderBy("container_count", ascending=False)
    
    def get_terminal_route_breakdown(self, df: DataFrame, terminal: str) -> DataFrame:
        return df.filter(col("terminal") == terminal) \
            .groupBy("route") \
            .agg(
                countDistinct("container_id").alias("container_count"),
                count("*").alias("total_events"),
                countDistinct("location").alias("location_count")
            ).orderBy("container_count", ascending=False)
    
    def get_yard_container_list(self, df: DataFrame, terminal: str, yard_location: str) -> DataFrame:
        yard_containers = df.filter(
            (col("terminal") == terminal) &
            (col("location") == yard_location)
        )
        
        window_spec = Window.partitionBy("container_id").orderBy(col("timestamp").desc())
        
        return yard_containers.withColumn("rank", col("rank").over(window_spec)) \
            .filter(col("rank") == 1) \
            .select(
                "container_id",
                "timestamp",
                "location",
                "status",
                "route",
                "vessel",
                "longitude",
                "latitude"
            ).orderBy("timestamp", ascending=False)
    
    def get_container_detail(self, df: DataFrame, container_id: str) -> dict:
        container_df = df.filter(col("container_id") == container_id)
        
        if container_df.count() == 0:
            return {"error": "集装箱未找到"}
        
        trajectory = container_df.orderBy("timestamp").collect()
        
        locations = [row["location"] for row in trajectory]
        timestamps = [row["timestamp"].strftime("%Y-%m-%d %H:%M:%S") if row["timestamp"] else None for row in trajectory]
        statuses = [row["status"] for row in trajectory]
        
        return {
            "container_id": container_id,
            "terminal": trajectory[0]["terminal"] if trajectory else None,
            "route": trajectory[0]["route"] if trajectory else None,
            "vessel": trajectory[0]["vessel"] if trajectory else None,
            "current_status": statuses[-1] if statuses else None,
            "current_location": locations[-1] if locations else None,
            "first_seen": timestamps[0] if timestamps else None,
            "last_seen": timestamps[-1] if timestamps else None,
            "total_events": len(trajectory),
            "trajectory": {
                "locations": locations,
                "timestamps": timestamps,
                "statuses": statuses,
                "longitudes": [row["longitude"] for row in trajectory],
                "latitudes": [row["latitude"] for row in trajectory]
            }
        }
    
    def get_drill_down_summary(self, df: DataFrame, terminal: str = None, 
                                yard: str = None, route: str = None) -> dict:
        filtered_df = df
        
        if terminal:
            filtered_df = filtered_df.filter(col("terminal") == terminal)
        
        if yard:
            filtered_df = filtered_df.filter(col("location") == yard)
        
        if route:
            filtered_df = filtered_df.filter(col("route") == route)
        
        summary = {
            "level": "terminal",
            "total_containers": filtered_df.select("container_id").distinct().count(),
            "total_events": filtered_df.count(),
            "terminals": [row["terminal"] for row in filtered_df.select("terminal").distinct().collect()],
            "yards": [row["location"] for row in filtered_df.filter(
                col("location").like("%YARD%") | col("location").like("%堆场%")
            ).select("location").distinct().collect()],
            "routes": [row["route"] for row in filtered_df.select("route").distinct().collect()]
        }
        
        if yard:
            summary["level"] = "yard"
        elif terminal:
            summary["level"] = "terminal"
        
        return summary
    
    def get_terminal_status_distribution(self, df: DataFrame, terminal: str) -> DataFrame:
        return df.filter(col("terminal") == terminal) \
            .groupBy("status") \
            .agg(
                countDistinct("container_id").alias("container_count"),
                count("*").alias("event_count")
            ).orderBy("container_count", ascending=False)
    
    def get_yard_status_distribution(self, df: DataFrame, terminal: str, yard: str) -> DataFrame:
        return df.filter(
            (col("terminal") == terminal) &
            (col("location") == yard)
        ).groupBy("status") \
         .agg(
             countDistinct("container_id").alias("container_count"),
             count("*").alias("event_count")
         ).orderBy("container_count", ascending=False)
    
    def get_time_range_data(self, df: DataFrame, terminal: str, 
                             start_time: str, end_time: str) -> DataFrame:
        return df.filter(
            (col("terminal") == terminal) &
            (col("timestamp") >= start_time) &
            (col("timestamp") <= end_time)
        ).orderBy("timestamp")
    
    def get_drill_down_tree(self, df: DataFrame) -> dict:
        terminals = self.get_terminal_overview(df).collect()
        
        tree = []
        for terminal in terminals[:5]:
            terminal_name = terminal["terminal"]
            
            yards = self.get_terminal_yard_breakdown(df, terminal_name).collect()
            routes = self.get_terminal_route_breakdown(df, terminal_name).collect()
            
            terminal_node = {
                "name": terminal_name,
                "type": "terminal",
                "container_count": terminal["container_count"],
                "total_events": terminal["total_events"],
                "children": []
            }
            
            for yard in yards[:3]:
                yard_node = {
                    "name": yard["location"],
                    "type": "yard",
                    "container_count": yard["container_count"],
                    "avg_stay_hours": yard["avg_stay_hours"]
                }
                terminal_node["children"].append(yard_node)
            
            for route in routes[:3]:
                route_node = {
                    "name": route["route"],
                    "type": "route",
                    "container_count": route["container_count"]
                }
                terminal_node["children"].append(route_node)
            
            tree.append(terminal_node)
        
        return tree