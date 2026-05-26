from .trajectory_tracker import TrajectoryTracker
from .yard_stay_analyzer import YardStayAnalyzer
from .gate_efficiency_analyzer import GateEfficiencyAnalyzer
from .flow_analyzer import FlowAnalyzer

class OfflineCalculator:
    def __init__(self, spark):
        self.spark = spark
        self.trajectory_tracker = TrajectoryTracker(spark)
        self.yard_analyzer = YardStayAnalyzer(spark)
        self.gate_analyzer = GateEfficiencyAnalyzer(spark)
        self.flow_analyzer = FlowAnalyzer(spark)
    
    def run_full_analysis(self, df):
        trajectory_df = self.trajectory_tracker.track_container_trajectory(df)
        yard_stay_df = self.yard_analyzer.calculate_yard_stay_duration(df)
        gate_pass_df = self.gate_analyzer.calculate_gate_pass_time(df)
        flow_df = self.flow_analyzer.analyze_container_flow(df)
        
        return {
            "trajectory": trajectory_df,
            "yard_stay": yard_stay_df,
            "gate_pass": gate_pass_df,
            "flow": flow_df
        }
    
    def get_dashboard_metrics(self, df):
        from pyspark.sql.functions import countDistinct, count, avg
        
        metrics = df.agg(
            countDistinct("container_id").alias("total_containers"),
            count("*").alias("total_events")
        ).collect()[0]
        
        yard_stats = self.yard_analyzer.get_average_stay_by_yard(df)
        gate_stats = self.gate_analyzer.get_average_pass_time_by_gate(df)
        
        avg_yard_stay = yard_stats.agg(avg("avg_stay_hours")).collect()[0][0]
        avg_gate_pass = gate_stats.agg(avg("avg_pass_seconds")).collect()[0][0]
        
        return {
            "total_containers": metrics["total_containers"],
            "total_events": metrics["total_events"],
            "avg_yard_stay_hours": avg_yard_stay,
            "avg_gate_pass_seconds": avg_gate_pass
        }