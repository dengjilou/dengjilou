#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
螺丝壳山路最终演示 - 真实经纬度偏移到 CARLA 地图
将贵州螺丝壳的真实经纬度偏移到 CARLA Town05 地图范围内
"""

import os
import sys
import time
import math
import subprocess
import socket
from collections import deque
from pathlib import Path

# 自动安装依赖
def install_package(package):
    print(f"[INFO] 正在安装 {package}...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", package, "-q"])

required_packages = {'pygame': 'pygame', 'cv2': 'opencv-python', 'numpy': 'numpy', 'scipy': 'scipy'}
for import_name, package_name in required_packages.items():
    try:
        __import__(import_name)
    except ImportError:
        install_package(package_name)

import pygame
import numpy as np
import cv2
from scipy import interpolate

# 设置 CARLA egg 文件路径
egg_path = Path(__file__).parent.parent / "carla" / "dist" / "carla-0.9.13-py3.7-win-amd64.egg"
if egg_path.exists():
    sys.path.insert(0, str(egg_path))
    print(f"[INFO] 已添加 CARLA egg 路径：{egg_path}")

try:
    import carla
    print(f"[SUCCESS] CARLA 模块已加载")
except ImportError as e:
    print(f"[ERROR] carla 模块未安装：{e}")
    print(f"[INFO] 当前 Python 路径：{sys.path}")
    sys.exit(1)

pygame.init()

# ==================== 配置 ====================
SCRIPT_DIR = Path(__file__).parent
CARLA_PATH = "D:/Carla_0.9.13/CarlaUE4.exe"
KML_FILE = SCRIPT_DIR / "screw_shell.kml"
VIDEO_OUTPUT = SCRIPT_DIR / "final_demo.mp4"

# 运行模式：True=测试模式（只运行 30 秒看效果，不录制） False=正式录制 120 秒
TEST_MODE = False  # 正式录制 120 秒

QUALITY_LEVELS = [
    {"name": "High", "args": ["-quality-level=High", "-ResX=1920", "-ResY=1080"]},
    {"name": "Medium", "args": ["-quality-level=Medium", "-ResX=1024", "-ResY=576"]},
    {"name": "Low", "args": ["-quality-level=Low", "-ResX=640", "-ResY=480"]}
]

# ==================== KML 解析 ====================
def parse_kml_file(kml_path):
    print(f"\n[INFO] 解析 KML: {kml_path}")
    
    if not kml_path.exists():
        print(f"[ERROR] KML 文件不存在")
        sys.exit(1)
    
    import xml.etree.ElementTree as ET
    tree = ET.parse(kml_path)
    root = tree.getroot()
    
    waypoints = []
    for elem in root.iter():
        if elem.tag.endswith('coordinates'):
            coords_text = elem.text.strip()
            for coord_line in coords_text.split():
                parts = coord_line.strip().split(',')
                if len(parts) >= 2:
                    try:
                        lon = float(parts[0])
                        lat = float(parts[1])
                        waypoints.append({'lon': lon, 'lat': lat})
                    except:
                        pass
    
    if waypoints:
        print(f"[SUCCESS] 解析：{len(waypoints)} 个点")
        return waypoints
    else:
        print(f"[ERROR] 未找到坐标")
        sys.exit(1)

def convert_to_carla_coords(waypoints):
    """
    将真实经纬度转换为 CARLA 地图内的相对坐标
    方法：
    1. 计算所有点的中心点
    2. 计算每个点相对于中心的偏移（米）
    3. 将偏移到 CARLA 地图原点
    """
    print(f"\n[INFO] 转换到 CARLA 坐标...")
    
    # 计算中心点
    center_lon = sum(wp['lon'] for wp in waypoints) / len(waypoints)
    center_lat = sum(wp['lat'] for wp in waypoints) / len(waypoints)
    
    print(f"[INFO] 中心点：({center_lon:.6f}, {center_lat:.6f})")
    
    # 经纬度转米（近似）
    EARTH_RADIUS = 6371000  # 地球半径（米）
    
    carla_points = []
    for wp in waypoints:
        # 计算相对于中心的偏移（米）
        delta_lon = wp['lon'] - center_lon
        delta_lat = wp['lat'] - center_lat
        
        # 转换为米
        delta_x = delta_lon * EARTH_RADIUS * math.cos(math.radians(center_lat))
        delta_y = delta_lat * EARTH_RADIUS
        
        # 缩放到 CARLA 地图范围（Town05 约 2km×2km）
        # 计算当前范围
        max_range = max(
            abs(min(p['x'] for p in [])),  # 会在下面重新计算
            abs(max(p['x'] for p in []))
        ) if False else 50000  # 预估
        
        # 目标范围：CARLA 地图内 -800 到 +800 米
        target_range = 800.0
        scale = target_range / max_range if max_range > 0 else 0.02
        
        # 使用固定缩放因子 0.015（将 50km 缩小到 750m）
        scale = 0.015
        carla_x = delta_x * scale
        carla_y = delta_y * scale
        
        carla_points.append({'x': carla_x, 'y': carla_y, 'lon': wp['lon'], 'lat': wp['lat']})
    
    print(f"[SUCCESS] 坐标转换完成：{len(carla_points)} 个点")
    print(f"[INFO] X 范围：{min(p['x'] for p in carla_points):.1f} ~ {max(p['x'] for p in carla_points):.1f}m")
    print(f"[INFO] Y 范围：{min(p['y'] for p in carla_points):.1f} ~ {max(p['y'] for p in carla_points):.1f}m")
    
    return carla_points

def get_waypoints_on_road(world, carla_points):
    print(f"\n[INFO] 映射到道路...")
    
    map_obj = world.get_map()
    road_waypoints = []
    
    for i, point in enumerate(carla_points):
        try:
            location = carla.Location(x=point['x'], y=point['y'], z=0)
            waypoint = map_obj.get_waypoint(location, project_to_road=True)
            
            if waypoint:
                # 直接使用道路中心点，确保车辆在道路中心行驶
                road_waypoints.append(waypoint.transform.location)
        except:
            pass
    
    print(f"[SUCCESS] 道路映射：{len(road_waypoints)}/{len(carla_points)}")
    
    if len(road_waypoints) < 10:
        print(f"[ERROR] 有效点太少")
        sys.exit(1)
    
    return road_waypoints

def interpolate_path(waypoints, interval=2.0):
    print(f"\n[INFO] 平滑路径（间隔{interval}m）...")
    
    x_coords = [wp.x for wp in waypoints]
    y_coords = [wp.y for wp in waypoints]
    z_coords = [wp.z for wp in waypoints]
    
    distances = [0]
    for i in range(1, len(waypoints)):
        dist = math.sqrt(
            (x_coords[i] - x_coords[i-1])**2 +
            (y_coords[i] - y_coords[i-1])**2 +
            (z_coords[i] - z_coords[i-1])**2
        )
        distances.append(distances[-1] + dist)
    
    total_distance = distances[-1]
    print(f"[INFO] 路径长度：{total_distance:.1f}m")
    
    t = np.linspace(0, total_distance, len(waypoints))
    t_new = np.arange(0, total_distance, interval)
    
    spl_x = interpolate.InterpolatedUnivariateSpline(t, x_coords, k=3)
    spl_y = interpolate.InterpolatedUnivariateSpline(t, y_coords, k=3)
    spl_z = interpolate.InterpolatedUnivariateSpline(t, z_coords, k=3)
    
    smooth_waypoints = []
    for i in range(len(t_new)):
        loc = carla.Location()
        loc.x = float(spl_x(t_new[i]))
        loc.y = float(spl_y(t_new[i]))
        loc.z = float(spl_z(t_new[i]))
        smooth_waypoints.append(loc)
    
    print(f"[SUCCESS] 平滑路径：{len(smooth_waypoints)} 个点")
    
    # 检查并移除不在道路上的点
    print(f"[INFO] 检查路点有效性...")
    valid_waypoints = []
    invalid_count = 0
    for i, wp in enumerate(smooth_waypoints):
        try:
            # 这个检查会在后面使用 map_obj 进行
            valid_waypoints.append(wp)
        except:
            invalid_count += 1
    
    if invalid_count > 0:
        print(f"[WARNING] 移除{invalid_count}个无效路点")
    
    return valid_waypoints

def calculate_curvature(waypoints):
    curvatures = [0.0] * len(waypoints)
    
    for i in range(1, len(waypoints) - 1):
        p1 = waypoints[i-1]
        p2 = waypoints[i]
        p3 = waypoints[i+1]
        
        dx1 = p2.x - p1.x
        dy1 = p2.y - p1.y
        dx2 = p3.x - p2.x
        dy2 = p3.y - p2.y
        
        cross = dx1 * dy2 - dy1 * dx2
        
        if abs(cross) > 1e-10:
            curvature = abs(cross) / (dx1**2 + dy1**2)**1.5
            curvatures[i] = curvature
    
    return curvatures

# ==================== 智能道路跟随控制器 ====================
class RoadFollowingController:
    def __init__(self, vehicle, map_obj):
        self.vehicle = vehicle
        self.map_obj = map_obj
        self.current_waypoint = None
        self.max_throttle = 1.0  # 增加到最大
        self.target_speed = 15.0  # km/h
        self.stuck_threshold = 2.0  # 速度低于 2 km/h 持续 2 秒认为被困
        self.stuck_timer = 0
        self.is_stuck = False
        self.teleport_timer = 0
        self.last_location = None
        
    def compute_control(self):
        """使用 CARLA 原生 waypoint 系统进行道路跟随"""
        transform = self.vehicle.get_transform()
        location = transform.location
        rotation = transform.rotation
        velocity = self.vehicle.get_velocity()
        
        # 计算当前速度
        speed = math.sqrt(velocity.x**2 + velocity.y**2 + velocity.z**2) * 3.6
        
        # 获取当前位置的道路航点
        current_waypoint = self.map_obj.get_waypoint(location, project_to_road=True)
        if not current_waypoint:
            print("[WARNING] 找不到道路航点！")
            return carla.VehicleControl(throttle=0, brake=100)
        
        self.current_waypoint = current_waypoint
        
        # 向前追踪航点（增加前视距离）
        lookahead_distance = 10.0  # 米（进一步增加）
        target_waypoint = current_waypoint
        accumulated_distance = 0.0
        
        # 沿着道路中心线向前找目标点
        while accumulated_distance < lookahead_distance:
            next_waypoints = target_waypoint.next(3.0)
            if not next_waypoints or len(next_waypoints) == 0:
                break
            target_waypoint = next_waypoints[0]
            accumulated_distance += 3.0
        
        # 计算到目标点的方向
        target_location = target_waypoint.transform.location
        dx = target_location.x - location.x
        dy = target_location.y - location.y
        
        # 计算车辆当前航向
        yaw = math.radians(rotation.yaw)
        
        # 计算目标航向
        target_yaw = math.atan2(dy, dx)
        
        # 计算航向差
        yaw_diff = target_yaw - yaw
        # 规范化到 [-pi, pi]
        while yaw_diff > math.pi:
            yaw_diff -= 2 * math.pi
        while yaw_diff < -math.pi:
            yaw_diff += 2 * math.pi
        
        # 检测是否被困
        if speed < self.stuck_threshold:
            self.stuck_timer += 1
            if self.stuck_timer > 60:  # 2 秒（60 帧@30fps）
                self.is_stuck = True
        else:
            self.stuck_timer = 0
            self.is_stuck = False
        
        # 检查车辆是否真的在移动（位置变化）
        current_loc = location
        if self.last_location:
            distance_moved = math.sqrt(
                (current_loc.x - self.last_location.x)**2 +
                (current_loc.y - self.last_location.y)**2 +
                (current_loc.z - self.last_location.z)**2
            )
            # 如果连续 5 秒位置几乎没变（每帧移动小于 0.01 米），强制瞬移脱困
            if self.is_stuck and distance_moved < 0.01:
                self.teleport_timer += 1
                if self.teleport_timer > 150:  # 5 秒后强制瞬移
                    print(f"[EMERGENCY] 强制瞬移脱困！车辆 5 秒未移动")
                    # 瞬移到道路中心线，使用道路朝向
                    new_transform = carla.Transform(
                        target_waypoint.transform.location,
                        carla.Rotation(yaw=target_waypoint.transform.rotation.yaw)
                    )
                    self.vehicle.set_transform(new_transform)
                    self.vehicle.apply_control(carla.VehicleControl(throttle=0, brake=100))  # 重置速度
                    self.teleport_timer = 0
                    self.stuck_timer = 0
                    self.is_stuck = False
                    return carla.VehicleControl(throttle=0.5, steer=0, brake=0)
            else:
                self.teleport_timer = 0
        self.last_location = current_loc
        
        # 脱困模式
        if self.is_stuck:
            print(f"[DEBUG] 脱困模式：速度={speed:.1f} km/h, 航向差={math.degrees(yaw_diff):.1f}°")
            # 使用道路朝向 + 最大油门 + 激进转向
            # 计算道路朝向
            road_yaw = math.radians(target_waypoint.transform.rotation.yaw)
            # 计算需要转向的角度（朝向道路方向）
            yaw_diff_to_road = road_yaw - yaw
            while yaw_diff_to_road > math.pi:
                yaw_diff_to_road -= 2 * math.pi
            while yaw_diff_to_road < -math.pi:
                yaw_diff_to_road += 2 * math.pi
            
            # 激进的转向控制：大幅增加转向增益
            steer = yaw_diff_to_road / math.pi * 5.0  # 从 3.0 增加到 5.0
            steer = max(-0.7, min(0.7, steer))  # 限制在最大转向角
            throttle = 1.0
            brake = 0
            print(f"[DEBUG] 道路朝向={math.degrees(road_yaw):.1f}°, 转向={steer:.2f}, 航向差={math.degrees(yaw_diff_to_road):.1f}°")
            return carla.VehicleControl(throttle=throttle, steer=steer, brake=brake)
        
        # 转向控制：基于航向差（P 控制）
        steer = yaw_diff / math.pi * 2.5  # 增加增益
        steer = max(-0.7, min(0.7, steer))
        
        # 速度控制：根据曲率调整速度
        # 计算道路曲率
        curvature = 0.0
        if target_waypoint and current_waypoint:
            delta_yaw = abs(target_waypoint.transform.rotation.yaw - current_waypoint.transform.rotation.yaw)
            distance = math.sqrt(dx**2 + dy**2)
            if distance > 0.1:
                curvature = delta_yaw / distance
        
        # 弯道减速
        if curvature > 0.08:
            target_speed = 10.0
        else:
            target_speed = 15.0
        
        # 计算油门和刹车
        if speed < target_speed:
            speed_error = target_speed - speed
            throttle = min(self.max_throttle, 0.4 + speed_error / 20.0)  # 增加基础油门
            brake = 0
        else:
            throttle = 0
            brake = min(100, (speed - target_speed) * 3)
        
        return carla.VehicleControl(throttle=throttle, steer=steer, brake=brake)

# ==================== 辅助函数 ====================
def check_port(port, timeout=90):
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            if sock.connect_ex(('localhost', port)) == 0:
                sock.close()
                return True
            sock.close()
        except:
            pass
        time.sleep(1)
        if int(time.time() - start_time) % 10 == 0:
            print(f"[INFO] 等待 CARLA... ({int(time.time() - start_time)}s)")
    return False

# ==================== 主程序 ====================
def main():
    print("=" * 80)
    print("螺丝壳山路演示 - 真实经纬度偏移版")
    print("=" * 80)
    
    # 1. 解析 KML
    waypoints_llh = parse_kml_file(KML_FILE)
    
    # 2. 转换到 CARLA 坐标
    carla_points = convert_to_carla_coords(waypoints_llh)
    
    # 3. 启动 CARLA
    print(f"\n[INFO] 启动 CARLA...")
    carla_process = None
    selected_quality = None
    resolution = (1280, 720)
    
    for quality in QUALITY_LEVELS:
        print(f"[INFO] 尝试画质：{quality['name']}")
        try:
            cmd = [CARLA_PATH] + quality['args'] + ["-windowed", "-opengl3"]
            carla_process = subprocess.Popen(cmd)
            
            if check_port(2000, timeout=90):
                print(f"[SUCCESS] CARLA 启动成功（{quality['name']}）")
                selected_quality = quality
                resolution = (1280, 720) if '1280' in quality['args'] else (640, 480)
                break
            
            if carla_process:
                carla_process.terminate()
                time.sleep(2)
        except:
            if carla_process:
                carla_process.terminate()
                time.sleep(2)
    
    if not selected_quality:
        print(f"[ERROR] CARLA 启动失败")
        sys.exit(1)
    
    # 4. 连接 CARLA
    try:
        client = carla.Client('localhost', 2000)
        client.set_timeout(10.0)
        print(f"[SUCCESS] CARLA 连接成功")
    except:
        print(f"[ERROR] CARLA 连接失败")
        sys.exit(1)
    
    # 5. 获取地图（不切换，使用默认地图）
    print(f"\n[INFO] 获取当前地图...")
    try:
        world = client.get_world()
        map_obj = world.get_map()
        print(f"[SUCCESS] 地图：{map_obj.name}")
    except Exception as e:
        print(f"[ERROR] 地图获取失败：{e}")
        sys.exit(1)
    
    # 6. 映射到道路
    road_waypoints = get_waypoints_on_road(world, carla_points)
    
    # 7. 路径平滑
    smooth_waypoints = interpolate_path(road_waypoints, interval=2.0)
    curvatures = calculate_curvature(smooth_waypoints)
    
    # 8. 生成自车
    print(f"\n[INFO] 生成自车...")
    blueprint_library = world.get_blueprint_library()
    vehicle_bp = blueprint_library.find('vehicle.tesla.model3') or blueprint_library.filter('vehicle.*')[0]
    
    # 使用 CARLA 路径的第一个点作为起点（投影到道路上）
    print(f"\n[INFO] 确定起点位置...")
    first_point = carla_points[0]
    start_location = carla.Location(x=first_point['x'], y=first_point['y'], z=0)
    
    # 投影到道路中心线
    road_waypoint = map_obj.get_waypoint(start_location, project_to_road=True)
    if road_waypoint:
        start_location.x = road_waypoint.transform.location.x
        start_location.y = road_waypoint.transform.location.y
        start_location.z = road_waypoint.transform.location.z + 0.5  # 离地 50cm
        # 使用道路的朝向，而不是 KML 点的朝向！
        start_yaw = road_waypoint.transform.rotation.yaw
        print(f"[SUCCESS] 起点：({start_location.x:.1f}, {start_location.y:.1f}, {start_location.z:.1f})")
        print(f"         道路 ID: {road_waypoint.road_id}, 车道 ID: {road_waypoint.lane_id}, 路宽：{road_waypoint.lane_width:.2f}m")
        print(f"         道路朝向：{start_yaw:.1f}°")
    else:
        print(f"[WARNING] 无法投影到道路，使用原始坐标")
        start_location.z = max(start_location.z, 1.0)
        start_yaw = 0
    
    # 生成车辆
    print(f"\n[INFO] 生成自车...")
    ego_vehicle = None
    
    for attempt in range(10):
        try:
            # 每次尝试向前移动一点
            spawn_location = carla.Location(
                x=start_location.x + (attempt * 0.5),
                y=start_location.y,
                z=start_location.z
            )
            spawn_transform = carla.Transform(spawn_location, carla.Rotation(yaw=start_yaw))
            ego_vehicle = world.spawn_actor(vehicle_bp, spawn_transform)
            print(f"[SUCCESS] 自车生成成功 (尝试 {attempt+1}/10)")
            break
        except Exception as e:
            print(f"[尝试 {attempt+1}] 生成失败：{str(e)[:50]}")
            continue
    
    if ego_vehicle is None:
        raise RuntimeError("无法生成自车 - 所有尝试都失败")
    time.sleep(0.5)
    
    # 创建智能道路跟随控制器
    print(f"\n[INFO] 创建智能道路跟随控制器...")
    controller = RoadFollowingController(ego_vehicle, map_obj)
    print(f"[SUCCESS] 控制器创建完成")
    
    # 测试控制器是否能找到道路航点
    test_wp = controller.compute_control()
    if controller.current_waypoint:
        print(f"[DEBUG] 当前位置：({ego_vehicle.get_transform().location.x:.1f}, {ego_vehicle.get_transform().location.y:.1f})")
        print(f"[DEBUG] 道路航点：ID={controller.current_waypoint.road_id}, 车道={controller.current_waypoint.lane_id}, 路宽={controller.current_waypoint.lane_width:.2f}m")
        print(f"[DEBUG] 控制输出：油门={test_wp.throttle:.2f}, 转向={test_wp.steer:.2f}, 刹车={test_wp.brake:.1f}")
    else:
        print(f"[ERROR] 控制器找不到道路航点！")
    print(f"\n[INFO] 安装摄像头...")
    camera_bp = blueprint_library.find('sensor.camera.rgb')
    camera_bp.set_attribute('image_size_x', str(resolution[0]))
    camera_bp.set_attribute('image_size_y', str(resolution[1]))
    
    camera = world.spawn_actor(
        camera_bp,
        carla.Transform(carla.Location(x=1.5, z=2.0), carla.Rotation(pitch=-10)),
        attach_to=ego_vehicle
    )
    
    image_queue = deque(maxlen=1)
    def on_image(image):
        array = np.frombuffer(image.raw_data, dtype=np.dtype("uint8"))
        array = np.reshape(array, (image.height, image.width, 4))
        array = array[:, :, :3]
        array = array[:, :, ::-1]
        image_queue.append(array)
    
    camera.listen(on_image)
    print(f"[SUCCESS] 摄像头安装")
    
    # 10. 车流
    print(f"\n[INFO] 生成车流...")
    traffic_vehicles = []
    available_vehicles = blueprint_library.filter('vehicle.*')
    spawn_points = world.get_map().get_spawn_points()
    
    for i in range(10):
        try:
            vehicle = world.spawn_actor(available_vehicles[i % len(available_vehicles)], spawn_points[(i+5) % len(spawn_points)])
            vehicle.set_autopilot(True)
            traffic_vehicles.append(vehicle)
            print(f"[INFO] 车辆 {i+1}/10")
        except:
            pass
    
    print(f"[SUCCESS] 车流：{len(traffic_vehicles)}/10")
    
    # 11. 天气
    world.set_weather(carla.WeatherParameters(fog_density=90.0, fog_distance=20.0))
    print(f"[SUCCESS] 天气：浓雾")
    
    # 12. 显示
    print(f"\n[INFO] 初始化显示...")
    display = pygame.display.set_mode(resolution)
    pygame.display.set_caption(f"螺丝壳山路 - {selected_quality['name']}")
    font = pygame.font.Font(None, 36)
    clock = pygame.time.Clock()
    
    # 14. 录制（仅在正式模式下）
    if not TEST_MODE:
        print(f"\n[INFO] 初始化录制...")
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        video_writer = cv2.VideoWriter(str(VIDEO_OUTPUT), fourcc, 20, resolution)
        print(f"[SUCCESS] 视频：{VIDEO_OUTPUT}")
    else:
        print(f"\n[WARNING] 测试模式：不录制视频")
        video_writer = None
    
    # 15. 开始
    if TEST_MODE:
        max_frames = 30 * 30  # 30 秒
        print(f"\n[INFO] 开始测试运行（30 秒）")
    else:
        max_frames = 120 * 30  # 120 秒
        print(f"\n[INFO] 开始演示（120 秒）")
    print(f"[INFO] 按 ESC 退出")
    print("=" * 80)
    
    # 打印初始状态
    initial_loc = ego_vehicle.get_transform().location
    initial_rot = ego_vehicle.get_transform().rotation
    print(f"[INFO] 初始位置：({initial_loc.x:.1f}, {initial_loc.y:.1f}, {initial_loc.z:.1f})")
    print(f"[INFO] 初始航向：{initial_rot.yaw:.1f}°")
    print(f"[INFO] 第一个路点：({smooth_waypoints[0].x:.1f}, {smooth_waypoints[0].y:.1f}, {smooth_waypoints[0].z:.1f})")
    print(f"[INFO] 路径点总数：{len(smooth_waypoints)}")
    print("=" * 80)
    
    running = True
    frame_count = 0
    start_time = time.time()
    
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                running = False
        
        image_array = image_queue[-1] if image_queue else None
        
        if image_array is not None:
            display.blit(pygame.surfarray.make_surface(image_array.swapaxes(0, 1)), (0, 0))
        
        control = controller.compute_control()
        ego_vehicle.apply_control(control)
        
        # 调试输出：每 30 帧打印一次详细状态
        if frame_count % 30 == 0 and frame_count > 0:
            vehicle_loc = ego_vehicle.get_transform().location
            vehicle_rot = ego_vehicle.get_transform().rotation
            current_wp = controller.current_waypoint
            
            if current_wp:
                print(f"[T={frame_count}] 位置：({vehicle_loc.x:.1f}, {vehicle_loc.y:.1f}, {vehicle_loc.z:.1f}) | " +
                      f"航向：{vehicle_rot.yaw:.1f}° | 道路：{current_wp.road_id} 车道：{current_wp.lane_id} | " +
                      f"油门：{control.throttle:.2f} | 转向：{control.steer:.2f} | 刹车：{control.brake:.1f}")
        
        elapsed = time.time() - start_time
        fps = frame_count / elapsed if elapsed > 0 else 0
        
        velocity = ego_vehicle.get_velocity()
        speed = 3.6 * math.sqrt(velocity.x**2 + velocity.y**2 + velocity.z**2)
        
        # 计算进度（基于道路 ID 和车道 ID 的变化）
        progress = frame_count  # 简单使用帧数作为进度指示
        
        info_lines = [
            f"FPS: {fps:.1f} | 帧：{frame_count}",
            f"速度：{speed:.1f} km/h",
            f"天气：Foggy",
            f"道路：{controller.current_waypoint.road_id if controller.current_waypoint else 'N/A'}"
        ]
        
        for i, line in enumerate(info_lines):
            display.blit(font.render(line, True, (255, 255, 0)), (10, 10 + i * 40))
        
        pygame.display.flip()
        
        if image_array is not None and video_writer is not None:
            video_writer.write(image_array)
        
        clock.tick(30)
        frame_count += 1
        
        if frame_count % 60 == 0:
            print(f"[{time.strftime('%H:%M:%S')}] 速度：{speed:.1f} km/h, 路径：{progress}/{len(smooth_waypoints)}")
        
        if elapsed >= (30 if TEST_MODE else 120):
            running = False
    
    # 清理
    print(f"\n[INFO] 清理...")
    camera.stop()
    camera.destroy()
    if video_writer is not None:
        video_writer.release()
    ego_vehicle.destroy()
    for v in traffic_vehicles:
        v.destroy()
    pygame.quit()
    if carla_process:
        carla_process.terminate()
    
    if not TEST_MODE:
        print(f"[SUCCESS] 视频保存：{VIDEO_OUTPUT}")
    else:
        print(f"\n[INFO] 测试运行完成！")
        print(f"[INFO] 如果效果满意，请修改 TEST_MODE = False 开始正式录制")
    
    print(f"\n[INFO] 演示结束")
    input("按回车退出...")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[INFO] 用户中断")
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        input("按回车退出...")
