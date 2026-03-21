#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CARLA 螺丝壳山路演示全自动脚本
"""

import os
import shutil
import subprocess
import time
import sys
import threading

# 目标目录
TARGET_DIR = os.path.dirname(os.path.abspath(__file__))
# 旧目录
OLD_DIR = "D:\\CARLA_Latest\\PythonAPI\\examples"
# CARLA 可执行文件路径
CARLA_EXE = "D:\\Carla_0.9.13\\CarlaUE4.exe"

def print_header(text):
    """打印带边框的标题"""
    print("=" * 60)
    print(text)
    print("=" * 60)

def backup_file(file_path):
    """备份文件"""
    if os.path.exists(file_path):
        backup_path = f"{file_path}.backup_{int(time.time())}"
        shutil.copy2(file_path, backup_path)
        print(f"已备份 {os.path.basename(file_path)} 到 {os.path.basename(backup_path)}")

def migrate_files():
    """从旧目录复制必要文件"""
    print_header("从旧目录迁移文件")
    
    # 检查旧目录是否存在
    if not os.path.exists(OLD_DIR):
        print(f"⚠️  旧目录 {OLD_DIR} 不存在，跳过迁移")
        return
    
    # 需要迁移的文件
    files_to_migrate = [
        "guizhou-260312.osm.pbf",
        "final_path.csv",
        "clip_screw_shell.py",
        "fix_screw_shell_maps.py"
    ]
    
    # 迁移文件
    for file_name in files_to_migrate:
        old_path = os.path.join(OLD_DIR, file_name)
        new_path = os.path.join(TARGET_DIR, file_name)
        
        if os.path.exists(old_path):
            try:
                shutil.copy2(old_path, new_path)
                print(f"✓ 迁移 {file_name} 成功")
            except Exception as e:
                print(f"⚠️  迁移 {file_name} 失败: {e}")
        else:
            print(f"⚠️  {file_name} 在旧目录中不存在，跳过")

def create_demo_screw_shell():
    """创建 demo_screw_shell.py"""
    print_header("创建 demo_screw_shell.py")
    demo_file = os.path.join(TARGET_DIR, "demo_screw_shell.py")
    backup_file(demo_file)
    
    content = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实时演示螺丝壳山路、动态车流、浓雾效果
"""

import os
import sys
import time
import pygame
import numpy as np
from carla import ColorConverter as cc

# 添加 CARLA Python API 路径
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import carla

def main():
    # 检查依赖
    try:
        import pygame
    except ImportError:
        print("⚠️  缺少 pygame 库，请运行: pip install pygame")
        return
    
    # 连接到 CARLA 服务器
    client = carla.Client('localhost', 2000)
    client.set_timeout(10.0)
    
    # 检查并生成地图
    map_path = os.path.join(os.path.dirname(__file__), 'screw_shell.xodr')
    if not os.path.exists(map_path):
        print("螺丝壳地图不存在，正在生成...")
        # 运行裁剪脚本
        clip_script = os.path.join(os.path.dirname(__file__), 'clip_screw_shell.py')
        if os.path.exists(clip_script):
            import subprocess
            subprocess.run([sys.executable, clip_script], cwd=os.path.dirname(__file__))
        else:
            print("裁剪脚本不存在，无法生成地图")
            return
    
    # 加载螺丝壳地图
    print("加载螺丝壳地图...")
    world = client.load_world('screw_shell')
    
    # 设置天气为浓雾
    weather = carla.WeatherParameters(
        cloudiness=90.0,
        precipitation=0.0,
        fog_density=0.8,
        fog_distance=10.0,
        wind_intensity=10.0
    )
    world.set_weather(weather)
    print("设置浓雾天气，能见度 < 20 米")
    
    # 获取地图和生成点
    map = world.get_map()
    spawn_points = map.get_spawn_points()
    
    if not spawn_points:
        print("没有找到生成点")
        return
    
    # 选择第一个生成点作为车辆起点
    spawn_point = spawn_points[0]
    
    # 生成 ego 车辆
    blueprint_library = world.get_blueprint_library()
    vehicle_bp = blueprint_library.find('vehicle.tesla.model3')
    vehicle = world.spawn_actor(vehicle_bp, spawn_point)
    
    if not vehicle:
        print("无法生成车辆")
        return
    
    print(f"生成车辆: {vehicle.type_id}")
    
    # 设置车辆自动驾驶
    vehicle.set_autopilot(True)
    print("开启车辆自动驾驶模式")
    
    # 生成动态车流
    print("生成动态车流...")
    traffic_manager = client.get_trafficmanager(8000)
    traffic_manager.set_global_distance_to_leading_vehicle(2.5)
    
    # 生成其他车辆
    vehicle_count = 30
    vehicles = [vehicle]
    
    for i in range(1, vehicle_count):
        if i < len(spawn_points):
            traffic_bp = blueprint_library.filter('vehicle.*')[i % len(blueprint_library.filter('vehicle.*'))]
            try:
                traffic_vehicle = world.spawn_actor(traffic_bp, spawn_points[i])
                if traffic_vehicle:
                    traffic_vehicle.set_autopilot(True, traffic_manager.get_port())
                    vehicles.append(traffic_vehicle)
                    print(f"生成交通车辆 {i}/{vehicle_count}")
            except:
                pass
    
    # 设置相机传感器
    camera_bp = blueprint_library.find('sensor.camera.rgb')
    camera_bp.set_attribute('image_size_x', '1920')
    camera_bp.set_attribute('image_size_y', '1080')
    camera_bp.set_attribute('fov', '90')
    
    # 相机安装位置
    camera_transform = carla.Transform(carla.Location(x=2.5, z=1.4))
    camera = world.spawn_actor(camera_bp, camera_transform, attach_to=vehicle)
    
    # 初始化 Pygame
    pygame.init()
    display = pygame.display.set_mode((1920, 1080), pygame.HWSURFACE | pygame.DOUBLEBUF)
    pygame.display.set_caption('CARLA 螺丝壳山路演示')
    
    # 相机回调函数
    camera_data = None
    
    def camera_callback(image):
        nonlocal camera_data
        image.convert(cc.Raw)
        array = np.frombuffer(image.raw_data, dtype=np.dtype("uint8"))
        array = np.reshape(array, (image.height, image.width, 4))
        array = array[:, :, :3]
        array = array[:, :, ::-1]
        camera_data = array
    
    camera.listen(lambda image: camera_callback(image))
    
    # 主循环
    try:
        print("开始演示...")
        print("按 ESC 键退出")
        
        clock = pygame.time.Clock()
        
        while True:
            # 处理 Pygame 事件
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    return
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        return
            
            # 显示相机图像
            if camera_data is not None:
                surface = pygame.surfarray.make_surface(camera_data.swapaxes(0, 1))
                display.blit(surface, (0, 0))
                pygame.display.flip()
            
            clock.tick(30)
            
    finally:
        # 清理资源
        print("清理资源...")
        camera.stop()
        for v in vehicles:
            if v.is_alive:
                v.destroy()
        pygame.quit()

if __name__ == '__main__':
    main()
'''
    
    with open(demo_file, 'w', encoding='utf-8') as f:
        f.write(content)
    print("✓ demo_screw_shell.py 创建完成")

def create_run_final():
    """创建 run_final.py"""
    print_header("创建 run_final.py")
    run_final_file = os.path.join(TARGET_DIR, "run_final.py")
    backup_file(run_final_file)
    
    content = '''#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
全自动录制螺丝壳山路视频脚本
生成两个视频：screw_shell_sunny.mp4 和 screw_shell_foggy.mp4
"""

import os
import sys
import time
import argparse
import numpy as np
import cv2

# 添加 CARLA Python API 路径
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

import carla

class PurePursuitController:
    def __init__(self, wheel_base=2.875, max_steer=1.22, lookahead_distance=5.0):
        self.wheel_base = wheel_base
        self.max_steer = max_steer
        self.lookahead_distance = lookahead_distance
    
    def run_step(self, vehicle_transform, waypoints):
        vehicle_location = vehicle_transform.location
        vehicle_rotation = vehicle_transform.rotation
        
        lookahead_point = None
        min_distance = float('inf')
        
        for waypoint in waypoints:
            distance = vehicle_location.distance(waypoint.transform.location)
            if distance >= self.lookahead_distance and distance < min_distance:
                lookahead_point = waypoint.transform.location
                min_distance = distance
        
        if lookahead_point is None and waypoints:
            lookahead_point = waypoints[-1].transform.location
        
        if lookahead_point is None:
            return 0.0
        
        dx = lookahead_point.x - vehicle_location.x
        dy = lookahead_point.y - vehicle_location.y
        
        heading = np.arctan2(dy, dx)
        vehicle_heading = np.radians(vehicle_rotation.yaw)
        
        steer = np.arctan2(2.0 * self.wheel_base * np.sin(heading - vehicle_heading), 
                          self.lookahead_distance)
        
        steer = np.clip(steer, -self.max_steer, self.max_steer)
        
        return steer

class CarlaSimulator:
    def __init__(self):
        self.client = None
        self.world = None
        self.vehicle = None
        self.camera = None
        self.vehicles = []
        self.controller = PurePursuitController()
    
    def connect(self):
        """连接到 CARLA 服务器"""
        try:
            self.client = carla.Client('localhost', 2000)
            self.client.set_timeout(30.0)
            self.world = self.client.get_world()
            print("成功连接到 CARLA 服务器")
            return True
        except Exception as e:
            print(f"连接 CARLA 服务器失败: {e}")
            return False
    
    def load_map(self, map_name):
        """加载地图"""
        # 检查并生成地图
        map_path = os.path.join(os.path.dirname(__file__), 'screw_shell.xodr')
        if not os.path.exists(map_path):
            print("螺丝壳地图不存在，正在生成...")
            # 运行裁剪脚本
            clip_script = os.path.join(os.path.dirname(__file__), 'clip_screw_shell.py')
            if os.path.exists(clip_script):
                import subprocess
                subprocess.run([sys.executable, clip_script], cwd=os.path.dirname(__file__))
            else:
                print("裁剪脚本不存在，无法生成地图")
                return False
        
        try:
            self.world = self.client.load_world(map_name)
            print(f"成功加载地图: {map_name}")
            return True
        except Exception as e:
            print(f"加载地图失败: {e}")
            return False
    
    def setup_weather(self, weather_type):
        """设置天气"""
        if weather_type == 'sunny':
            weather = carla.WeatherParameters(
                cloudiness=10.0,
                precipitation=0.0,
                fog_density=0.0,
                sun_altitude_angle=75.0
            )
        elif weather_type == 'foggy':
            weather = carla.WeatherParameters(
                cloudiness=90.0,
                precipitation=0.0,
                fog_density=0.8,
                fog_distance=10.0,
                wind_intensity=10.0
            )
        else:
            weather = carla.WeatherParameters()
        
        self.world.set_weather(weather)
        print(f"设置天气: {weather_type}")
        return weather_type
    
    def spawn_vehicle(self):
        """生成车辆"""
        blueprint_library = self.world.get_blueprint_library()
        vehicle_bp = blueprint_library.find('vehicle.tesla.model3')
        
        spawn_points = self.world.get_map().get_spawn_points()
        if not spawn_points:
            print("没有找到生成点")
            return False
        
        spawn_point = spawn_points[0]
        
        try:
            self.vehicle = self.world.spawn_actor(vehicle_bp, spawn_point)
            print(f"生成车辆: {self.vehicle.type_id}")
            self.vehicles.append(self.vehicle)
            return True
        except Exception as e:
            print(f"生成车辆失败: {e}")
            return False
    
    def setup_traffic(self, vehicle_count=8):
        """设置交通"""
        traffic_manager = self.client.get_trafficmanager(8000)
        traffic_manager.set_global_distance_to_leading_vehicle(2.5)
        
        blueprint_library = self.world.get_blueprint_library()
        spawn_points = self.world.get_map().get_spawn_points()
        
        for i in range(1, vehicle_count):
            if i < len(spawn_points):
                traffic_bp = blueprint_library.filter('vehicle.*')[i % len(blueprint_library.filter('vehicle.*'))]
                try:
                    traffic_vehicle = self.world.spawn_actor(traffic_bp, spawn_points[i])
                    if traffic_vehicle:
                        traffic_vehicle.set_autopilot(True, traffic_manager.get_port())
                        self.vehicles.append(traffic_vehicle)
                except:
                    pass
        
        print(f"生成 {len(self.vehicles) - 1} 辆交通车辆")
    
    def setup_camera(self):
        """设置相机"""
        blueprint_library = self.world.get_blueprint_library()
        camera_bp = blueprint_library.find('sensor.camera.rgb')
        camera_bp.set_attribute('image_size_x', '1280')
        camera_bp.set_attribute('image_size_y', '720')
        camera_bp.set_attribute('fov', '90')
        
        camera_transform = carla.Transform(carla.Location(x=2.5, z=1.4))
        self.camera = self.world.spawn_actor(camera_bp, camera_transform, attach_to=self.vehicle)
        print("相机已设置，分辨率: 1280x720")
    
    def get_path_from_csv(self, csv_path):
        """从CSV文件获取路径点"""
        waypoints = []
        try:
            with open(csv_path, 'r') as f:
                for line in f:
                    if line.strip():
                        parts = line.strip().split(',')
                        if len(parts) >= 2:
                            x = float(parts[0])
                            y = float(parts[1])
                            # 创建临时位置和变换
                            location = carla.Location(x=x, y=y, z=0.5)
                            transform = carla.Transform(location)
                            # 创建临时waypoint
                            waypoint = type('obj', (object,), {'transform': transform})
                            waypoints.append(waypoint)
            print(f"从 {csv_path} 加载了 {len(waypoints)} 个路径点")
        except Exception as e:
            print(f"加载路径点失败: {e}")
        return waypoints
    
    def run_simulation(self, duration=120, weather_type='sunny'):
        """运行模拟并录制视频"""
        print(f"运行模拟 {duration} 秒...")
        
        # 获取路径点
        csv_path = os.path.join(os.path.dirname(__file__), 'final_path.csv')
        waypoints = self.get_path_from_csv(csv_path)
        
        # 准备视频录制
        output_video = os.path.join(os.path.dirname(__file__), f'screw_shell_{weather_type}.mp4')
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        video_writer = cv2.VideoWriter(output_video, fourcc, 30, (1280, 720))
        print(f"开始录制视频: {output_video}")
        
        # 相机数据
        camera_data = None
        
        def camera_callback(image):
            nonlocal camera_data
            image.convert(carla.ColorConverter.Raw)
            array = np.frombuffer(image.raw_data, dtype=np.dtype("uint8"))
            array = np.reshape(array, (image.height, image.width, 4))
            array = array[:, :, :3]
            camera_data = array
        
        self.camera.listen(lambda image: camera_callback(image))
        
        start_time = time.time()
        elapsed_time = 0
        
        while elapsed_time < duration:
            # 计算转向
            if waypoints:
                transform = self.vehicle.get_transform()
                steer = self.controller.run_step(transform, waypoints)
                self.vehicle.apply_control(carla.VehicleControl(throttle=0.5, steer=float(steer), brake=0.0))
            
            # 处理相机数据
            if camera_data is not None:
                # 叠加信息
                frame = camera_data.copy()
                
                # 计算时间
                elapsed_time = time.time() - start_time
                time_text = f"Time: {elapsed_time:.1f}s"
                
                # 计算速度
                velocity = self.vehicle.get_velocity()
                speed = np.sqrt(velocity.x**2 + velocity.y**2 + velocity.z**2) * 3.6  # m/s to km/h
                speed_text = f"Speed: {speed:.1f} km/h"
                
                # 天气信息
                weather_text = f"Weather: {weather_type}"
                
                # 叠加文字
                cv2.putText(frame, time_text, (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                cv2.putText(frame, speed_text, (20, 80), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                cv2.putText(frame, weather_text, (20, 120), cv2.FONT_HERSHEY_SIMPLEX, 1, (255, 255, 255), 2)
                
                # 写入视频
                video_writer.write(frame)
            
            time.sleep(0.033)  # 30 fps
        
        # 停止录制
        video_writer.release()
        self.camera.stop()
        print(f"视频生成完成: {output_video}")
    
    def cleanup(self):
        """清理资源"""
        print("清理资源...")
        
        if self.camera:
            self.camera.stop()
            self.camera.destroy()
        
        for vehicle in self.vehicles:
            if vehicle.is_alive:
                vehicle.destroy()
        
        self.vehicles = []
        self.vehicle = None
        self.camera = None

def main():
    # 检查依赖
    try:
        import cv2
    except ImportError:
        print("⚠️  缺少 opencv-python 库，请运行: pip install opencv-python")
        return
    
    parser = argparse.ArgumentParser(description='录制螺丝壳山路视频')
    parser.add_argument('--weather', type=str, default='sunny', choices=['sunny', 'foggy'],
                        help='天气类型')
    args = parser.parse_args()
    
    simulator = CarlaSimulator()
    
    # 连接到 CARLA
    if not simulator.connect():
        return
    
    # 加载螺丝壳地图
    if not simulator.load_map('screw_shell'):
        simulator.cleanup()
        return
    
    try:
        # 生成车辆
        if not simulator.spawn_vehicle():
            return
        
        # 生成交通
        simulator.setup_traffic()
        
        # 设置天气
        weather_type = simulator.setup_weather(args.weather)
        
        # 设置相机
        simulator.setup_camera()
        
        # 运行模拟
        simulator.run_simulation(120, weather_type)
        
        print("\\n=== 任务完成 ===")
        print(f"视频已生成: screw_shell_{weather_type}.mp4")
        
    finally:
        simulator.cleanup()

if __name__ == '__main__':
    main()
'''
    
    with open(run_final_file, 'w', encoding='utf-8') as f:
        f.write(content)
    print("✓ run_final.py 创建完成")

def create_auto_run():
    """创建 auto_run.bat"""
    print_header("创建 auto_run.bat")
    auto_run_file = os.path.join(TARGET_DIR, "auto_run.bat")
    backup_file(auto_run_file)
    
    content = '''@echo off
chcp 65001 > nul

echo ============================================
echo CARLA 螺丝壳山路演示一键运行脚本
echo ============================================

:: 激活 conda 环境
echo 激活 conda 环境 carla_0.9.13...
call conda activate carla_0.9.13
if %errorlevel% neq 0 (
    echo 激活环境失败，请确保 conda 环境 carla_0.9.13 已创建
    pause
    exit /b 1
)

:: 切换到脚本目录
cd /d D:\\Carla_0.9.13\\PythonAPI\\examples

:: 运行演示脚本
echo 运行实时演示...
python demo_screw_shell.py

pause
'''
    
    with open(auto_run_file, 'w', encoding='utf-8') as f:
        f.write(content)
    print("✓ auto_run.bat 创建完成")

def setup_environment():
    """设置环境"""
    print_header("设置环境")
    
    # 激活 conda 环境
    print("激活 conda 环境 carla_0.9.13...")
    try:
        # 检查 conda 环境是否存在
        result = subprocess.run(
            "conda env list", 
            shell=True, 
            capture_output=True, 
            text=True
        )
        if "carla_0.9.13" not in result.stdout:
            print("创建 conda 环境 carla_0.9.13...")
            subprocess.run(
                "conda create -n carla_0.9.13 python=3.7 -y", 
                shell=True
            )
        else:
            print("conda 环境 carla_0.9.13 已存在")
    except Exception as e:
        print(f"设置 conda 环境失败: {e}")
    
    # 安装依赖
    print("安装所需依赖...")
    try:
        subprocess.run(
            "conda activate carla_0.9.13 && pip install pygame numpy opencv-python", 
            shell=True
        )
        print("✓ 依赖安装完成")
    except Exception as e:
        print(f"安装依赖失败: {e}")

def start_carla_server():
    """启动 CARLA 服务器"""
    print_header("启动 CARLA 服务器")
    
    if not os.path.exists(CARLA_EXE):
        print(f"⚠️  CARLA 可执行文件不存在: {CARLA_EXE}")
        return False
    
    print("启动 CarlaUE4.exe...")
    try:
        # 在后台启动 CARLA 服务器
        subprocess.Popen(CARLA_EXE, shell=True)
        print("✓ CARLA 服务器已启动")
        # 等待服务器启动
        time.sleep(10)
        return True
    except Exception as e:
        print(f"启动 CARLA 服务器失败: {e}")
        return False

def run_demo():
    """运行演示脚本"""
    print_header("运行实时演示")
    
    demo_file = os.path.join(TARGET_DIR, "demo_screw_shell.py")
    try:
        # 激活环境并运行演示
        subprocess.run(
            "conda activate carla_0.9.13 && python demo_screw_shell.py", 
            shell=True
        )
    except Exception as e:
        print(f"运行演示失败: {e}")

def main():
    """主函数"""
    print_header("CARLA 螺丝壳山路演示全自动脚本")
    
    # 1. 迁移文件
    migrate_files()
    
    # 2. 创建脚本
    create_demo_screw_shell()
    create_run_final()
    create_auto_run()
    
    # 3. 设置环境
    setup_environment()
    
    # 4. 启动 CARLA 服务器
    if start_carla_server():
        # 5. 运行演示
        run_demo()
    else:
        print("⚠️  CARLA 服务器启动失败，无法运行演示")
    
    print_header("任务完成")
    print("所有操作已完成！")
    print("您可以通过以下方式运行：")
    print("1. 实时演示：python demo_screw_shell.py")
    print("2. 录制晴天视频：python run_final.py --weather sunny")
    print("3. 录制雾天视频：python run_final.py --weather foggy")
    print("4. 一键运行：双击 auto_run.bat")

if __name__ == "__main__":
    main()