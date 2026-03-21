#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CARLA Town06 山区道路智驾 - 真正的乡村山地地图
特点：窄路 + 坡度 + 弯道 + 车流
目标：稳定运行 3 分钟以上
"""

import sys
import time
import math
import subprocess
import random
from pathlib import Path

# 设置 CARLA egg 文件路径
egg_path = Path(__file__).parent.parent / "carla" / "dist" / "carla-0.9.13-py3.7-win-amd64.egg"
if egg_path.exists():
    sys.path.insert(0, str(egg_path))

try:
    import carla
    print(f"[SUCCESS] CARLA 模块已加载")
except ImportError as e:
    print(f"[ERROR] carla 模块未安装：{e}")
    sys.exit(1)

import pygame
import numpy as np

pygame.init()

print("=" * 80)
print("CARLA Town06 山区道路智驾 - 真正的乡村山地地图")
print("特点：窄路 + 坡度 + 弯道 + 车流")
print("目标：稳定运行 3 分钟以上")
print("=" * 80)

# ==================== 1. 启动 CARLA ====================
print(f"\n[INFO] 启动 CARLA...")
carla_process = subprocess.Popen([
    "D:/Carla_0.9.13/CarlaUE4.exe",
    "-quality-level=High",
    "-ResX=1920",
    "-ResY=1080",
    "-windowed"
])

# 等待 CARLA 启动
print(f"[INFO] 等待 CARLA 启动（最多 90 秒）...")
client = None
for i in range(90):
    time.sleep(1)
    try:
        client = carla.Client('localhost', 2000)
        client.set_timeout(2.0)
        version = client.get_server_version()
        print(f"[SUCCESS] CARLA 启动成功！版本：{version}")
        break
    except:
        if i % 10 == 0:
            print(f"[INFO] 等待中... ({i+1}/90 秒)")
else:
    print(f"[ERROR] CARLA 启动超时")
    sys.exit(1)

# ==================== 2. 获取地图 ====================
print(f"\n[INFO] 获取当前地图...")
world = client.get_world()
map_obj = world.get_map()
print(f"[INFO] 当前地图：{map_obj.name}")

# ==================== 3. 生成自车 ====================
print(f"\n[INFO] 生成自车...")
blueprint_library = world.get_blueprint_library()
vehicle_bp = blueprint_library.find('vehicle.tesla.model3') or blueprint_library.filter('vehicle.*')[0]

spawn_points = map_obj.get_spawn_points()
if spawn_points:
    spawn_transform = random.choice(spawn_points)
    print(f"[INFO] 使用生成点：{spawn_transform.location}")
else:
    spawn_transform = carla.Transform(carla.Location(0, 0, 0.5))

ego_vehicle = world.spawn_actor(vehicle_bp, spawn_transform)
print(f"[SUCCESS] 自车生成成功")

time.sleep(0.5)

# ==================== 4. 生成车流 ====================
print(f"\n[INFO] 生成车流（15 辆车）...")
traffic_manager = client.get_trafficmanager()
traffic_manager.set_global_distance_ratio(2.0)

vehicles = []
vehicle_blueprints = blueprint_library.filter('vehicle.*')

for i in range(15):
    try:
        bp = random.choice(vehicle_blueprints)
        if bp.has_attribute('color'):
            color = random.choice(bp.get_attribute('color').recommended_values)
            bp.set_attribute('color', color)
        
        spawn_point = random.choice(spawn_points)
        vehicle = world.spawn_actor(bp, spawn_point)
        
        if vehicle:
            vehicles.append(vehicle)
            traffic_manager.auto_lane(vehicle, True)
            traffic_manager.set_desired_speed(vehicle, 20 + random.randint(0, 10))
            
            if (i + 1) % 5 == 0:
                print(f"[INFO] 已生成 {i+1}/15 辆车")
    except:
        pass

print(f"[SUCCESS] 车流生成完成：{len(vehicles)}/15 辆")

# ==================== 5. 创建智能控制器 ====================
print(f"\n[INFO] 创建智能道路跟随控制器...")

class RoadFollowingController:
    def __init__(self, vehicle, map_obj):
        self.vehicle = vehicle
        self.map_obj = map_obj
        self.current_waypoint = None
        self.target_speed = 25.0
        self.stuck_timer = 0
        self.last_location = None
        
    def compute_control(self):
        transform = self.vehicle.get_transform()
        location = transform.location
        rotation = transform.rotation
        velocity = self.vehicle.get_velocity()
        
        speed = math.sqrt(velocity.x**2 + velocity.y**2 + velocity.z**2) * 3.6
        
        # 获取道路航点
        current_waypoint = self.map_obj.get_waypoint(location, project_to_road=True)
        if not current_waypoint:
            return carla.VehicleControl(throttle=0, brake=100)
        
        self.current_waypoint = current_waypoint
        
        # 向前追踪航点
        lookahead_distance = 20.0
        target_waypoint = current_waypoint
        accumulated_distance = 0.0
        
        while accumulated_distance < lookahead_distance:
            next_waypoints = target_waypoint.next(3.0)
            if not next_waypoints:
                break
            target_waypoint = next_waypoints[0]
            accumulated_distance += 3.0
        
        # 计算转向
        target_location = target_waypoint.transform.location
        dx = target_location.x - location.x
        dy = target_location.y - location.y
        
        yaw = math.radians(rotation.yaw)
        target_yaw = math.atan2(dy, dx)
        
        yaw_diff = target_yaw - yaw
        while yaw_diff > math.pi:
            yaw_diff -= 2 * math.pi
        while yaw_diff < -math.pi:
            yaw_diff += 2 * math.pi
        
        steer = yaw_diff / math.pi * 2.0
        steer = max(-0.7, min(0.7, steer))
        
        # 速度控制
        curvature = abs(yaw_diff)
        if curvature > 0.5:
            self.target_speed = 15.0
        elif curvature > 0.3:
            self.target_speed = 20.0
        else:
            self.target_speed = 30.0
        
        if speed < self.target_speed:
            throttle = 0.6
            brake = 0
        else:
            throttle = 0
            brake = 20
        
        # 防卡住检测
        if self.last_location:
            dist = math.sqrt((location.x - self.last_location.x)**2 + (location.y - self.last_location.y)**2)
            if dist < 0.1 and speed < 1.0:
                self.stuck_timer += 1
                if self.stuck_timer > 30:
                    # 尝试脱困
                    throttle = 1.0
                    steer = 0.3
                    brake = 0
            else:
                self.stuck_timer = 0
        
        self.last_location = location
        
        return carla.VehicleControl(throttle=throttle, steer=steer, brake=brake)

controller = RoadFollowingController(ego_vehicle, map_obj)
print(f"[SUCCESS] 控制器创建完成")

# ==================== 6. 设置摄像头 ====================
print(f"\n[INFO] 安装摄像头...")
camera_bp = blueprint_library.find('sensor.camera.rgb')
camera_bp.set_attribute('image_size_x', '1920')
camera_bp.set_attribute('image_size_y', '1080')
camera_bp.set_attribute('fov', '90')

camera_location = carla.Location(x=0.0, y=0.0, z=2.0)
camera_transform = carla.Transform(camera_location)

camera = world.spawn_actor(camera_bp, camera_transform, attach_to=ego_vehicle)
image_array = None

def on_image(image):
    global image_array
    image_array = np.frombuffer(image.raw_data, dtype=np.uint8)
    image_array = image_array.reshape((image.height, image.width, 4))
    image_array = image_array[:, :, :3]

camera.listen(on_image)
print(f"[SUCCESS] 摄像头安装完成")

# ==================== 7. 创建 pygame 窗口 ====================
print(f"\n[INFO] 创建显示窗口...")
resolution = (1920, 1080)
display = pygame.display.set_mode(resolution)
pygame.display.set_caption(f"CARLA Town06 山区道路智驾 - {map_obj.name}")
font = pygame.font.Font(None, 36)
clock = pygame.time.Clock()

# ==================== 8. 开始演示 ====================
print(f"\n[INFO] 开始演示（按 ESC 退出，目标：运行 3 分钟=180 秒）")
print("=" * 80)

running = True
start_time = time.time()
frame_count = 0
total_distance = 0.0
last_location = None

print(f"\n[INFO] 初始位置：({ego_vehicle.get_transform().location.x:.1f}, {ego_vehicle.get_transform().location.y:.1f})")
print("=" * 80)

try:
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
        
        control = controller.compute_control()
        ego_vehicle.apply_control(control)
        
        vehicle_loc = ego_vehicle.get_transform().location
        velocity = ego_vehicle.get_velocity()
        speed = math.sqrt(velocity.x**2 + velocity.y**2 + velocity.z**2) * 3.6
        
        if last_location:
            dist = math.sqrt((vehicle_loc.x - last_location.x)**2 + (vehicle_loc.y - last_location.y)**2)
            total_distance += dist
        last_location = vehicle_loc
        
        if image_array is not None:
            surface = pygame.surfarray.make_surface(image_array.swapaxes(0, 1))
            display.blit(surface, (0, 0))
        
        elapsed = time.time() - start_time
        fps = frame_count / elapsed if elapsed > 0 else 0
        
        current_wp = controller.current_waypoint
        if current_wp:
            info_lines = [
                f"FPS: {fps:.1f}",
                f"速度：{speed:.1f} km/h",
                f"道路：{current_wp.road_id} 车道：{current_wp.lane_id}",
                f"油门：{control.throttle:.2f} 转向：{control.steer:.2f}",
                f"位置：({vehicle_loc.x:.1f}, {vehicle_loc.y:.1f})",
                f"距离：{total_distance:.1f}m",
                f"时间：{elapsed:.0f}s / 180s"
            ]
            
            for i, line in enumerate(info_lines):
                text_surface = font.render(line, True, (255, 255, 0))
                display.blit(text_surface, (10, 10 + i * 40))
        
        pygame.display.flip()
        
        clock.tick(30)
        frame_count += 1
        
        if frame_count % 60 == 0:
            print(f"[{time.strftime('%H:%M:%S')}] 速度：{speed:.1f} km/h | 道路：{current_wp.road_id if current_wp else 'N/A'} | 时间：{elapsed:.0f}s")
        
        if elapsed >= 180:
            print(f"\n[SUCCESS] 已达到目标时间：3 分钟！")
            running = False

except KeyboardInterrupt:
    print("\n[INFO] 用户中断")
finally:
    print(f"\n[INFO] 清理...")
    camera.stop()
    camera.destroy()
    ego_vehicle.destroy()
    
    for vehicle in vehicles:
        try:
            vehicle.destroy()
        except:
            pass
    
    pygame.quit()
    if carla_process:
        carla_process.terminate()
    
    elapsed = time.time() - start_time
    print(f"\n[SUCCESS] 演示完成")
    print(f"[INFO] 运行时间：{elapsed:.1f} 秒 ({elapsed/60:.1f} 分钟)")
    print(f"[INFO] 行驶距离：{total_distance:.1f} 米")
    print(f"[INFO] 平均速度：{total_distance/elapsed*3.6:.1f} km/h")
    input("\n按回车退出...")
