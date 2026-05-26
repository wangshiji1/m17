@echo off
chcp 65001
echo ========================================================
echo   集装箱码头大数据分析平台 - Windows 启动脚本
echo ========================================================
echo.

cd /d "%~dp0"

echo [1/3] 生成示例数据...
python scripts/generate_sample_data.py

echo.
echo [2/3] 安装依赖...
pip install -r requirements.txt

echo.
echo [3/3] 启动后端服务...
start "后端API" python -m uvicorn backend.api.main:app --host 0.0.0.0 --port 8000 --reload

echo.
echo 等待服务启动...
timeout /t 10

echo.
echo 加载示例数据...
curl -X POST "http://localhost:8000/data/load?file_path=%cd%\data\sample_data.csv"

echo.
echo ========================================================
echo   系统启动完成!
echo ========================================================
echo.
echo 后端 API: http://localhost:8000
echo API 文档: http://localhost:8000/docs
echo 前端页面: %cd%\frontend\index.html
echo.
pause