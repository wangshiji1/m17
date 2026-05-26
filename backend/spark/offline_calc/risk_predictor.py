from pyspark.sql import DataFrame, Window
from pyspark.sql.functions import col, lag, unix_timestamp, when, sum as _sum, avg, max as _max, min as _min, count, first, last, desc, asc, lit, datediff, current_date
from pyspark.sql.types import DoubleType, IntegerType, StringType
from datetime import datetime, timedelta

class RiskPredictor:
    def __init__(self, spark):
        self.spark = spark
        self.risk_threshold_high = 72
        self.risk_threshold_medium = 48
    
    def calculate_container_risk_score(self, df: DataFrame) -> DataFrame:
        window_spec = Window.partitionBy("container_id").orderBy("timestamp")
        
        df_with_prev = df.withColumn("prev_location", lag("location", 1).over(window_spec)) \
            .withColumn("prev_timestamp", lag("timestamp", 1).over(window_spec))
        
        yard_stays = df_with_prev.filter(
            (col("location").like("%YARD%") | col("location").like("%堆场%"))
        ).withColumn("stay_duration",
            when(col("prev_timestamp").isNotNull(),
                 (unix_timestamp("timestamp") - unix_timestamp("prev_timestamp")) / 3600
                 ).otherwise(0)
        )
        
        container_risk = yard_stays.groupBy("container_id", "terminal", "route").agg(
            _max("stay_duration").alias("max_stay_hours"),
            avg("stay_duration").alias("avg_stay_hours"),
            count("*").alias("yard_visits"),
            last("timestamp").alias("last_seen_time"),
            last("location").alias("current_location"),
            last("status").alias("current_status")
        )
        
        container_risk = container_risk.withColumn("days_in_system",
            datediff(current_date(), col("last_seen_time").cast("date"))
        ).withColumn("risk_score",
            when(col("max_stay_hours") > 168, 90)
            .when(col("max_stay_hours") > 120, 75)
            .when(col("max_stay_hours") > self.risk_threshold_high, 60)
            .when(col("max_stay_hours") > self.risk_threshold_medium, 40)
            .when(col("max_stay_hours") > 24, 20)
            .otherwise(5)
        ).withColumn("risk_level",
            when(col("risk_score") >= 70, "高风险")
            .when(col("risk_score") >= 40, "中风险")
            .otherwise("低风险")
        ).withColumn("risk_color",
            when(col("risk_level") == "高风险", "#ef4444")
            .when(col("risk_level") == "中风险", "#f59e0b")
            .otherwise("#10b981")
        )
        
        return container_risk
    
    def get_high_risk_containers(self, df: DataFrame, min_score: int = 70) -> DataFrame:
        risk_df = self.calculate_container_risk_score(df)
        return risk_df.filter(col("risk_score") >= min_score) \
            .orderBy("risk_score", ascending=False)
    
    def get_risk_distribution(self, df: DataFrame) -> DataFrame:
        risk_df = self.calculate_container_risk_score(df)
        return risk_df.groupBy("risk_level", "risk_color") \
            .agg(count("*").alias("container_count")) \
            .orderBy(
                when(col("risk_level") == "高风险", 1)
                .when(col("risk_level") == "中风险", 2)
                .otherwise(3)
            )
    
    def get_risk_by_terminal(self, df: DataFrame) -> DataFrame:
        risk_df = self.calculate_container_risk_score(df)
        return risk_df.groupBy("terminal") \
            .agg(
                count("*").alias("total_containers"),
                sum(when(col("risk_level") == "高风险", 1).otherwise(0)).alias("high_risk_count"),
                sum(when(col("risk_level") == "中风险", 1).otherwise(0)).alias("medium_risk_count"),
                sum(when(col("risk_level") == "低风险", 1).otherwise(0)).alias("low_risk_count"),
                avg("risk_score").alias("avg_risk_score"),
                avg("max_stay_hours").alias("avg_max_stay_hours")
            ) \
            .orderBy("avg_risk_score", ascending=False)
    
    def get_risk_by_route(self, df: DataFrame) -> DataFrame:
        risk_df = self.calculate_container_risk_score(df)
        return risk_df.groupBy("route") \
            .agg(
                count("*").alias("total_containers"),
                sum(when(col("risk_level") == "高风险", 1).otherwise(0)).alias("high_risk_count"),
                sum(when(col("risk_level") == "中风险", 1).otherwise(0)).alias("medium_risk_count"),
                avg("risk_score").alias("avg_risk_score"),
                avg("max_stay_hours").alias("avg_max_stay_hours")
            ) \
            .orderBy("avg_risk_score", ascending=False)
    
    def get_risk_trend(self, df: DataFrame, days: int = 7) -> DataFrame:
        from pyspark.sql.functions import date_format, window
        
        risk_df = self.calculate_container_risk_score(df)
        
        return risk_df.withColumn("date", date_format("last_seen_time", "yyyy-MM-dd")) \
            .groupBy("date", "risk_level") \
            .agg(count("*").alias("container_count")) \
            .orderBy("date")
    
    def predict_risk_for_container(self, df: DataFrame, container_id: str) -> dict:
        container_risk = self.calculate_container_risk_score(df) \
            .filter(col("container_id") == container_id)
        
        if container_risk.count() == 0:
            return {"error": "集装箱未找到"}
        
        risk_data = container_risk.first()
        
        prediction = {
            "container_id": container_id,
            "risk_score": risk_data["risk_score"],
            "risk_level": risk_data["risk_level"],
            "max_stay_hours": risk_data["max_stay_hours"],
            "avg_stay_hours": risk_data["avg_stay_hours"],
            "current_location": risk_data["current_location"],
            "days_in_system": risk_data["days_in_system"],
            "recommendation": self._generate_recommendation(risk_data)
        }
        
        return prediction
    
    def _generate_recommendation(self, risk_data) -> str:
        if risk_data["risk_level"] == "高风险":
            return "建议立即处理：联系货主、核查单证、考虑转堆或提箱"
        elif risk_data["risk_level"] == "中风险":
            return "建议关注：监控动态、提前准备单证、联系相关方"
        else:
            return "正常监控即可"
    
    def get_risk_dashboard_metrics(self, df: DataFrame) -> dict:
        risk_df = self.calculate_container_risk_score(df)
        
        total = risk_df.count()
        high_risk = risk_df.filter(col("risk_level") == "高风险").count()
        medium_risk = risk_df.filter(col("risk_level") == "中风险").count()
        low_risk = risk_df.filter(col("risk_level") == "低风险").count()
        
        return {
            "total_containers": total,
            "high_risk_count": high_risk,
            "medium_risk_count": medium_risk,
            "low_risk_count": low_risk,
            "high_risk_rate": round(high_risk / total * 100, 2) if total > 0 else 0,
            "avg_risk_score": risk_df.agg(avg("risk_score")).first()[0]
        }