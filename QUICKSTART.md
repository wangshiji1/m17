# 快速启动指南

## 方式一：一键启动（推荐）

### Windows 用户
双击运行 `start.bat` 即可完成所有启动步骤。

### 通用方式
```bash
python run.py
```

## 方式二：分步启动

### 1. 安装依赖
```bash
pip install -r requirements.txt
```

### 2. 生成示例数据
```bash
python scripts/generate_sample_data.py
```

### 3. 启动后端服务
```bash
python -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000 --reload
```

### 4. 加载数据
```bash
curl -X POST "http://localhost:8000/data/load?file_path=./data/sample_data.csv"
```

### 5. 打开前端
直接在浏览器中打开 `frontend/index.html`

## 访问地址

- **前端大屏**: `frontend/index.html`
- **后端 API**: `http://localhost:8000`
- **API 文档**: `http://localhost:8000/docs`

## 功能使用

### 1. 多维度筛选
- 选择码头、航线、时间范围
- 点击"应用筛选"按钮更新数据

### 2. 集装箱轨迹查询
- 在地图面板输入箱号
- 点击查询按钮查看轨迹

### 3. 导出报表
- 点击右上角"导出报表"按钮
- 选择 PDF 或 Excel 格式
- 报表生成在 `reports/` 目录

## 系统架构

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   数据接入层    │────▶│   数据清洗层    │────▶│   离线计算层    │
│  (Kafka/CSV)    │     │  (去重/标准化)  │     │ (轨迹/停留/效率)│
└─────────────────┘     └─────────────────┘     └─────────────────┘
                                                         │
                                                         ▼
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   前端可视化    │◀────│    API服务      │◀────│   实时计算层    │
│  (ECharts大屏)  │     │   (FastAPI)     │     │  (Spark Streaming)│
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

## 核心模块说明

| 模块 | 文件 | 功能说明 |
|------|------|----------|
| 数据接入 | [ingestion.py](backend/spark/data_ingestion/ingestion.py) | 支持 Kafka、CSV、JDBC 多源接入 |
| 数据清洗 | [cleaner.py](backend/spark/data_cleaning/cleaner.py) | 去重、缺失值处理、格式校验 |
| 轨迹追踪 | [trajectory_tracker.py](backend/spark/offline_calc/trajectory_tracker.py) | 集装箱全路径追踪 |
| 堆场分析 | [yard_stay_analyzer.py](backend/spark/offline_calc/yard_stay_analyzer.py) | 堆场停留时长分析 |
| 闸口效率 | [gate_efficiency_analyzer.py](backend/spark/offline_calc/gate_efficiency_analyzer.py) | 闸口通行效率统计 |
| 流转分析 | [flow_analyzer.py](backend/spark/offline_calc/flow_analyzer.py) | 链路流转分析 |
| 实时处理 | [processor.py](backend/spark/realtime/processor.py) | 基于 Spark Streaming 的实时统计 |
| API 服务 | [main.py](backend/api/main.py) | FastAPI 接口服务 |
| 报表生成 | [generator.py](backend/report/generator.py) | PDF/Excel 报表导出 |
