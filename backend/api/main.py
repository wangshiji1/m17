from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from backend.spark.session import create_spark_session
from backend.spark.data_ingestion.ingestion import ContainerDataIngestion
from backend.spark.data_cleaning.cleaner import DataCleaner
from backend.spark.offline_calc import OfflineCalculator
from backend.report.generator import ReportGenerator
from config.settings import config

app = FastAPI(title="集装箱码头大数据分析平台 API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

spark = create_spark_session()
ingestion = ContainerDataIngestion(spark)
cleaner = DataCleaner(spark)
calculator = OfflineCalculator(spark)
report_generator = ReportGenerator()

current_df = None

class FilterParams(BaseModel):
    terminal: Optional[str] = None
    route: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None

def apply_filters(df, params: FilterParams):
    if df is None:
        return None
    
    if params.terminal:
        df = cleaner.filter_by_terminal(df, params.terminal)
    
    if params.route:
        df = cleaner.filter_by_route(df, params.route)
    
    if params.start_time and params.end_time:
        df = cleaner.filter_by_time_range(df, params.start_time, params.end_time)
    
    return df

@app.get("/")
async def root():
    return {"message": "集装箱码头大数据分析平台 API", "version": "1.0"}

@app.post("/data/load")
async def load_data(file_path: str = Query(..., description="CSV数据文件路径")):
    global current_df
    try:
        raw_df = ingestion.read_csv_batch(file_path)
        current_df = cleaner.clean_data_pipeline(raw_df)
        count = current_df.count()
        return {"status": "success", "message": f"数据加载成功，共 {count} 条记录"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/data/sample")
async def get_sample_data(limit: int = 10):
    if current_df is None:
        raise HTTPException(status_code=404, detail="未加载数据")
    try:
        sample = current_df.limit(limit).toPandas().to_dict(orient="records")
        return {"status": "success", "data": sample}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/dashboard/metrics")
async def get_dashboard_metrics(
    terminal: Optional[str] = None,
    route: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None
):
    if current_df is None:
        raise HTTPException(status_code=404, detail="未加载数据")
    try:
        params = FilterParams(terminal=terminal, route=route, start_time=start_time, end_time=end_time)
        filtered_df = apply_filters(current_df, params)
        metrics = calculator.get_dashboard_metrics(filtered_df)
        return {"status": "success", "data": metrics}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/trajectory/{container_id}")
async def get_container_trajectory(container_id: str):
    if current_df is None:
        raise HTTPException(status_code=404, detail="未加载数据")
    try:
        trajectory = calculator.trajectory_tracker.get_container_full_path(current_df, container_id)
        data = trajectory.toPandas().to_dict(orient="records")
        return {"status": "success", "data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/yard/stay-analysis")
async def get_yard_stay_analysis(
    terminal: Optional[str] = None,
    route: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None
):
    if current_df is None:
        raise HTTPException(status_code=404, detail="未加载数据")
    try:
        params = FilterParams(terminal=terminal, route=route, start_time=start_time, end_time=end_time)
        filtered_df = apply_filters(current_df, params)
        
        yard_stats = calculator.yard_analyzer.get_average_stay_by_yard(filtered_df)
        distribution = calculator.yard_analyzer.get_yard_stay_distribution(filtered_df)
        trend = calculator.yard_analyzer.get_stay_trend_by_day(filtered_df)
        
        return {
            "status": "success",
            "data": {
                "yard_stats": yard_stats.toPandas().to_dict(orient="records"),
                "distribution": distribution.toPandas().to_dict(orient="records"),
                "trend": trend.toPandas().to_dict(orient="records")
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/gate/efficiency")
async def get_gate_efficiency(
    terminal: Optional[str] = None,
    route: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None
):
    if current_df is None:
        raise HTTPException(status_code=404, detail="未加载数据")
    try:
        params = FilterParams(terminal=terminal, route=route, start_time=start_time, end_time=end_time)
        filtered_df = apply_filters(current_df, params)
        
        gate_stats = calculator.gate_analyzer.get_average_pass_time_by_gate(filtered_df)
        hourly_stats = calculator.gate_analyzer.get_gate_efficiency_by_hour(filtered_df)
        daily_stats = calculator.gate_analyzer.get_gate_efficiency_by_day(filtered_df)
        
        return {
            "status": "success",
            "data": {
                "gate_stats": gate_stats.toPandas().to_dict(orient="records"),
                "hourly_stats": hourly_stats.toPandas().to_dict(orient="records"),
                "daily_stats": daily_stats.toPandas().to_dict(orient="records")
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/flow/analysis")
async def get_flow_analysis(
    terminal: Optional[str] = None,
    route: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None
):
    if current_df is None:
        raise HTTPException(status_code=404, detail="未加载数据")
    try:
        params = FilterParams(terminal=terminal, route=route, start_time=start_time, end_time=end_time)
        filtered_df = apply_filters(current_df, params)
        
        flow_patterns = calculator.flow_analyzer.get_flow_patterns(filtered_df)
        route_efficiency = calculator.flow_analyzer.get_route_efficiency_analysis(filtered_df)
        flow_stats = calculator.flow_analyzer.get_flow_statistics(filtered_df)
        
        return {
            "status": "success",
            "data": {
                "flow_patterns": flow_patterns.limit(20).toPandas().to_dict(orient="records"),
                "route_efficiency": route_efficiency.toPandas().to_dict(orient="records"),
                "flow_stats": flow_stats.toPandas().to_dict(orient="records")
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/options/terminals")
async def get_terminal_options():
    if current_df is None:
        raise HTTPException(status_code=404, detail="未加载数据")
    try:
        terminals = current_df.select("terminal").distinct().toPandas().to_dict(orient="records")
        return {"status": "success", "data": [t["terminal"] for t in terminals if t["terminal"]]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/options/routes")
async def get_route_options():
    if current_df is None:
        raise HTTPException(status_code=404, detail="未加载数据")
    try:
        routes = current_df.select("route").distinct().toPandas().to_dict(orient="records")
        return {"status": "success", "data": [r["route"] for r in routes if r["route"]]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/report/generate")
async def generate_report(
    terminal: Optional[str] = None,
    route: Optional[str] = None,
    start_time: Optional[str] = None,
    end_time: Optional[str] = None,
    report_format: str = Query("pdf", description="报表格式: pdf 或 excel")
):
    if current_df is None:
        raise HTTPException(status_code=404, detail="未加载数据")
    try:
        params = FilterParams(terminal=terminal, route=route, start_time=start_time, end_time=end_time)
        filtered_df = apply_filters(current_df, params)
        
        metrics = calculator.get_dashboard_metrics(filtered_df)
        yard_stats = calculator.yard_analyzer.get_average_stay_by_yard(filtered_df)
        gate_stats = calculator.gate_analyzer.get_average_pass_time_by_gate(filtered_df)
        route_efficiency = calculator.flow_analyzer.get_route_efficiency_analysis(filtered_df)
        
        yard_data = yard_stats.toPandas().to_dict(orient="records")
        gate_data = gate_stats.toPandas().to_dict(orient="records")
        flow_data = route_efficiency.toPandas().to_dict(orient="records")
        
        filters = {
            "terminal": terminal,
            "route": route,
            "start_time": start_time,
            "end_time": end_time
        }
        
        filename = report_generator.generate_analysis_report(
            metrics, yard_data, gate_data, flow_data, filters, report_format
        )
        
        return {"status": "success", "message": f"报表生成成功", "file_path": filename}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=config.API_HOST, port=config.API_PORT)