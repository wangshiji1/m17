import subprocess
import sys
import os
import webbrowser
import time

def run_command(cmd, description):
    print(f"\n{'='*60}")
    print(f"开始: {description}")
    print(f"命令: {cmd}")
    print('='*60)
    
    process = subprocess.Popen(cmd, shell=True)
    return process

def main():
    print("\n" + "="*60)
    print("集装箱码头大数据分析平台 - 启动脚本")
    print("="*60)
    
    base_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(base_dir)
    
    print("\n1. 检查数据目录...")
    os.makedirs('data', exist_ok=True)
    os.makedirs('data/raw', exist_ok=True)
    os.makedirs('data/warehouse', exist_ok=True)
    os.makedirs('data/checkpoint', exist_ok=True)
    os.makedirs('reports', exist_ok=True)
    
    sample_data_path = 'data/sample_data.csv'
    if not os.path.exists(sample_data_path):
        print("\n2. 生成示例数据...")
        subprocess.run([sys.executable, 'scripts/generate_sample_data.py'], check=True)
    else:
        print(f"\n2. 示例数据已存在: {sample_data_path}")
    
    print("\n3. 安装依赖...")
    subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'], check=True)
    
    print("\n4. 启动后端 API 服务...")
    api_process = subprocess.Popen(
        [sys.executable, '-m', 'uvicorn', 'backend.api.main:app', '--host', '0.0.0.0', '--port', '8000', '--reload'],
        shell=False
    )
    
    print("\n等待 API 服务启动...")
    time.sleep(8)
    
    print("\n5. 加载示例数据到系统...")
    load_data_cmd = f'curl -X POST "http://localhost:8000/data/load?file_path={os.path.abspath(sample_data_path)}"'
    try:
        subprocess.run(load_data_cmd, shell=True, timeout=30)
    except:
        print("数据加载可能需要更长时间，请稍后手动调用 API")
    
    print("\n6. 打开前端可视化大屏...")
    frontend_path = os.path.abspath('frontend/index.html')
    webbrowser.open(f'file://{frontend_path}')
    
    print("\n" + "="*60)
    print("系统启动完成!")
    print("="*60)
    print(f"\n后端 API: http://localhost:8000")
    print(f"API 文档: http://localhost:8000/docs")
    print(f"前端页面: {frontend_path}")
    print("\n按 Ctrl+C 停止所有服务")
    print("="*60 + "\n")
    
    try:
        api_process.wait()
    except KeyboardInterrupt:
        print("\n正在停止服务...")
        api_process.terminate()
        print("服务已停止")

if __name__ == '__main__':
    main()