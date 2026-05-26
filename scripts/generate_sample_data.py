import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import string
import os

def generate_container_id():
    prefix = ''.join(random.choices(string.ascii_uppercase, k=4))
    suffix = ''.join(random.choices(string.digits, k=7))
    return prefix + suffix

def generate_sample_data(num_containers=100, events_per_container=20, output_path='data/sample_data.csv'):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    terminals = ['洋山港', '外高桥', '宁波舟山港', '深圳盐田港', '青岛港', '天津港']
    routes = ['远东-欧洲', '远东-北美', '亚洲内部', '欧洲-北美', '澳新航线', '中东航线']
    statuses = ['运输中', '待装卸', '堆场存放', '等待中转', '已装船', '已卸船', '待提箱']
    locations = ['GATE_入口', 'YARD_A', 'YARD_B', 'YARD_C', 'YARD_D', '泊位1', '泊位2', '泊位3', 'GATE_出口', '中转区']
    vessels = ['中远之星', '中海环球', '马士基-埃德蒙顿', '地中海-奥斯陆', '达飞-泰特斯']
    
    containers = [generate_container_id() for _ in range(num_containers)]
    
    data = []
    
    for container_id in containers:
        terminal = random.choice(terminals)
        route = random.choice(routes)
        vessel = random.choice(vessels)
        
        base_time = datetime.now() - timedelta(days=random.randint(1, 30))
        
        num_events = random.randint(10, events_per_container)
        event_locations = random.sample(locations, k=random.randint(3, min(len(locations), 8)))
        
        for i, location in enumerate(event_locations):
            event_time = base_time + timedelta(
                hours=random.randint(0, 5),
                minutes=random.randint(0, 59)
            )
            base_time = event_time + timedelta(hours=random.randint(1, 72))
            
            if 'YARD' in location:
                base_time = base_time + timedelta(hours=random.randint(24, 120))
            
            longitude = 118.5 + random.uniform(-2, 2)
            latitude = 31.5 + random.uniform(-2, 2)
            status = random.choice(statuses)
            
            if location.startswith('YARD'):
                status = '堆场存放'
            elif 'GATE' in location:
                status = '运输中' if '入口' in location else '待提箱'
            elif '泊位' in location:
                status = random.choice(['已装船', '已卸船', '待装卸'])
            
            data.append({
                'container_id': container_id,
                'timestamp': event_time.strftime('%Y-%m-%d %H:%M:%S'),
                'longitude': round(longitude, 6),
                'latitude': round(latitude, 6),
                'location': location,
                'status': status,
                'vessel': vessel,
                'route': route,
                'terminal': terminal
            })
    
    df = pd.DataFrame(data)
    df = df.sort_values(['container_id', 'timestamp'])
    df.to_csv(output_path, index=False, encoding='utf-8-sig')
    
    print(f"示例数据已生成: {output_path}")
    print(f"共生成 {len(df)} 条记录，{num_containers} 个集装箱")
    print(f"时间范围: {df['timestamp'].min()} ~ {df['timestamp'].max()}")
    
    return output_path

if __name__ == '__main__':
    generate_sample_data(num_containers=200, events_per_container=25)