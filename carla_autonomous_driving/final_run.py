#!/usr/bin/env python3
"""
final_run.py - 螺丝壳山路浓雾自动驾驶终极演示脚本
功能：自动裁剪地图、转换格式、启动服务器、加载地图、设置天气、生成车流、启动自车、实时显示
作者：AI Assistant
版本：1.0.0
"""

import os
import sys
import subprocess
import time
import socket
import traceback

# 日志输出函数
def log_info(msg):
    print(f"[INFO] {msg}")

def log_success(msg):
    print(f"[✓] {msg}")

def log_error(msg):
    print(f"[✗] {msg}")

def log_step(step_num, msg):
    print(f"\n{'='*60}")
    print(f"步骤 {step_num}: {msg}")
    print('='*60)

# 检查CARLA环境
def check_carla_environment():
    """检查CARLA Python API是否可用"""
    try:
        import carla
        log_success("CARLA Python API 已加载 (版本 0.9.13)")
        return True
    except ImportError:
        log_error("CARLA Python API 未找到")
        print("\n请手动激活conda环境后重新运行:")
        print("  conda activate carla_0.9.13")
        print("  python final_run.py")
        return False

# 安装Python包
def install_package(package_name):
    """安装指定的Python包"""
    try:
        log_info(f"正在安装 {package_name}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", package_name], 
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log_success(f"{package_name} 安装成功")
        return True
    except Exception as e:
        log_error(f"{package_name} 安装失败: {e}")
        return False

def check_and_install_dependencies():
    """检查并安装所需的依赖包"""
    log_step(1, "环境准备 - 检查依赖")
    
    required_packages = {
        'osmium': 'osmium',
        'pygame': 'pygame',
        'cv2': 'opencv-python',
        'numpy': 'numpy'
    }
    
    missing_packages = []
    for module, package in required_packages.items():
        try:
            __import__(module)
            log_success(f"{package} 已安装")
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        log_info(f"需要安装以下包: {', '.join(missing_packages)}")
        for package in missing_packages:
            if not install_package(package):
                log_error(f"无法安装 {package}，请手动安装")
                return False
    else:
        log_success("所有依赖包已安装")
    
    return True

# 地图裁剪
def clip_osm_map():
    """使用osmium裁剪OSM地图"""
    log_step(2, "地图裁剪")
    
    input_file = "guizhou-260312.osm.pbf"
    output_file = "screw_shell_core.osm.pbf"
    
    # 检查输入文件
    if not os.path.exists(input_file):
        log_error(f"输入文件不存在: {input_file}")
        log_info("请确保 guizhou-260312.osm.pbf 在当前目录下")
        return False
    
    # 螺丝壳核心路段bbox
    bbox = [107.41, 26.26, 107.43, 26.27]
    
    log_info(f"输入文件: {input_file}")
    log_info(f"输出文件: {output_file}")
    log_info(f"裁剪范围: {bbox}")
    
    try:
        # 使用osmium命令行工具裁剪
        cmd = [
            "osmium", "extract",
            "--bbox", f"{bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]}",
            "--overwrite",
            input_file,
            "-o", output_file
        ]
        
        log_info(f"执行: {' '.join(cmd)}")
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode != 0:
            log_error(f"裁剪失败: {result.stderr}")
            return False
        
        if os.path.exists(output_file):
            file_size = os.path.getsize(output_file) / 1024  # KB
            log_success(f"裁剪完成，输出文件大小: {file_size:.2f} KB")
            return True
        else:
            log_error("裁剪失败，未生成输出文件")
            return False
            
    except FileNotFoundError:
        log_error("osmium命令未找到，尝试安装...")
        if install_package('osmium'):
            return clip_osm_map()  # 重试
        return False
    except Exception as e:
        log_error(f"裁剪过程中出错: {e}")
        traceback.print_exc()
        return False

# 地图转换
def convert_osm_to_xodr():
    """将OSM转换为XODR格式"""
    log_step(3, "地图转换 (OSM -> XODR)")
    
    import carla
    
    input_file = "screw_shell_core.osm.pbf"
    output_file = "screw_shell.xodr"
    
    if not os.path.exists(input_file):
        log_error(f"输入文件不存在: {input_file}")
        return False
    
    log_info(f"输入: {input_file}")
    log_info(f"输出: {output_file}")
    
    try:
        # 设置转换参数
        settings = carla.Osm2OdrSettings()
        settings.set_osm_way_types(["primary", "secondary", "tertiary", "unclassified", "residential"])
        settings.elevation_layer_height = 1.0
        settings.default_lane_width = 3.5
        settings.generate_traffic_lights = False
        
        log_info("转换参数:")
        log_info(f"  道路类型: {settings.get_osm_way_types()}")
        log_info(f"  车道宽度: {settings.default_lane_width}m")
        log_info(f"  高程层高度: {settings.elevation_layer_height}m")
        
        # 执行转换
        log_info("正在转换...")
        xodr_content = carla.Osm2Odr.convert(input_file, settings)
        
        # 写入输出文件
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(xodr_content)
        
        if os.path.exists(output_file):
            file_size = os.path.getsize(output_file) / 1024  # KB
            log_success(f"转换完成，输出文件大小: {file_size:.2f} KB")
            return True
        else:
            log_error("转换失败，未生成输出文件")
            return False
            
    except Exception as e:
        log_error(f"转换过程中出错: {e}")
        traceback.print_exc()
        return False

# 检查服务器状态
def is_server_running():
    """检查CARLA服务器是否运行"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        result = sock.connect_ex(('localhost', 2000))
        sock.close()
        return result == 0
    except:
        return False

# 启动CARLA服务器
def start_carla_server():
    """启动CARLA服务器"""
    log_step(4, "启动CARLA服务器")
    
    if is_server_running():
        log_success("CARLA服务器已在运行")
        return True
    
    # 查找CARLA可执行文件
    carla_paths = [
        r"D:\Carla_0.9.13\CarlaUE4.exe",
        r"D:\CARLA_Latest\CarlaUE4.exe",
        r"..\..\CarlaUE4.exe"
    ]
    
    carla_exe = None
    for path in carla_paths:
        if os.path.exists(path):
            carla_exe = path
            break
    
    if not carla_exe:
        log_error("找不到CarlaUE4.exe")
        log_info("请确保CARLA安装在以下路径之一:")
        for path in carla_paths:
            log_info(f"  {path}")
        return False
    
    log_info(f"找到CARLA: {carla_exe}")
    
    # 启动服务器（低画质参数）
    try:
        cmd = [
            carla_exe,
            "-quality-level=Low",
            "-ResX=640",
            "-ResY=480",
            "-windowed",
            "-RenderOffScreen"  # 可选：无窗口渲染
        ]
        
        log_info("启动CARLA服务器 (低画质模式)...")
        log_info("参数: -quality-level=Low -ResX=640 -ResY=480 -windowed")
        
        subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        # 等待服务器就绪
        log_info("等待服务器就绪...")
        max_wait = 90  # 最多等待90秒
        check_interval = 2
        
        for i in range(0, max_wait, check_interval):
            if is_server_running():
                log_success("CARLA服务器已就绪")
                time.sleep(3)  # 额外等待确保完全启动
                return True
            log_info(f"等待中... ({i}/{max_wait}秒)")
            time.sleep(check_interval)
        
        log_error("服务器启动超时")
        return False
        
    except Exception as e:
        log_error(f"启动服务器失败: {e}")
        return False

# 加载地图
def load_map():
    """加载转换后的地图"""
    log_step(5, "加载地图")
    
    import carla
    
    map_file = "screw_shell.xodr"
    
    if not os.path.exists(map_file):
        log_error(f"地图文件不存在: {map_file}")
        return None
    
    try:
        # 连接CARLA客户端
        log_info("连接CARLA客户端...")
        client = carla.Client('localhost', 2000)
        client.set_timeout(30.0)
        
        # 读取XODR文件
        log_info(f"读取地图文件: {map_file}")
        with open(map_file, 'r', encoding='utf-8') as f:
            xodr_data = f.read()
        
        # 生成OpenDRIVE世界
        log_info("生成OpenDRIVE世界...")
        world = client.generate_opendrive_world(xodr_data)
        
        log_success("地图加载成功")
        time.sleep(2)  # 等待地图完全加载
        return world
        
    except Exception as e:
        log_error(f"加载地图失败: {e}")
        traceback.print_exc()
        return None

# 设置天气
def set_weather(world):
    """设置浓雾天气"""
    log_step(6, "设置浓雾天气")
    
    import carla
    
    try:
        weather = carla.WeatherParameters(
            fog_density=90.0,        # 雾密度
            fog_distance=20.0,       # 雾距离（能见度约20米）
            fog_falloff=1.0,         # 雾衰减
            sun_altitude_angle=-30.0, # 太阳高度角（黄昏效果）
            precipitation=0.0,       # 无降水
            cloudiness=0.5           # 中等云量
        )
        
        world.set_weather(weather)
        log_success("浓雾天气设置成功")
        log_info("天气参数:")
        log_info(f"  雾密度: {weather.fog_density}%")
        log_info(f"  能见度: {weather.fog_distance}米")
        log_info(f"  太阳高度角: {weather.sun_altitude_angle}°")
        
    except Exception as e:
        log_error(f"设置天气失败: {e}")

# 生成车流
def spawn_traffic():
    """生成动态车流"""
    log_step(7, "生成动态车流 (10辆车)")
    
    traffic_script = "generate_traffic.py"
    
    if not os.path.exists(traffic_script):
        log_error(f"找不到车流脚本: {traffic_script}")
        log_info("请确保 generate_traffic.py 在当前目录下")
        return False
    
    try:
        log_info("调用 generate_traffic.py 生成10辆动态车辆...")
        result = subprocess.run(
            [sys.executable, traffic_script, "-n", "10", "-w", "0"],
            capture_output=True,
            text=True,
            timeout=60
        )
        
        if result.returncode == 0:
            log_success("车流生成成功")
            return True
        else:
            log_error(f"车流生成失败: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        log_error("车流生成超时")
        return False
    except Exception as e:
        log_error(f"生成车流时出错: {e}")
        return False

# 生成自车
def spawn_ego_vehicle(world):
    """生成自车（特斯拉Model 3）"""
    log_step(8, "生成自车 (特斯拉Model 3)")
    
    import carla
    
    try:
        blueprint_library = world.get_blueprint_library()
        
        # 获取特斯拉Model 3蓝图
        vehicle_bp = blueprint_library.filter('vehicle.tesla.model3')[0]
        vehicle_bp.set_attribute('role_name', 'ego')
        
        # 获取生成点
        spawn_points = world.get_map().get_spawn_points()
        
        if not spawn_points:
            log_error("没有可用的生成点")
            return None
        
        # 尝试在第一个生成点生成车辆
        spawn_point = spawn_points[0]
        
        log_info(f"尝试在生成点生成车辆...")
        vehicle = world.try_spawn_actor(vehicle_bp, spawn_point)
        
        if vehicle is None:
            # 尝试其他生成点
            log_info("第一个生成点被占用，尝试其他生成点...")
            for i, point in enumerate(spawn_points[1:], 2):
                vehicle = world.try_spawn_actor(vehicle_bp, point)
                if vehicle:
                    log_info(f"在第 {i} 个生成点成功生成车辆")
                    break
        
        if vehicle is None:
            log_error("所有生成点都被占用，无法生成车辆")
            return None
        
        # 开启自动驾驶
        log_info("开启自动驾驶模式...")
        vehicle.set_autopilot(True)
        
        log_success(f"特斯拉Model 3生成成功，ID: {vehicle.id}")
        return vehicle
        
    except Exception as e:
        log_error(f"生成自车失败: {e}")
        traceback.print_exc()
        return None

# 实时显示
def run_display_loop(world, vehicle):
    """运行pygame显示循环"""
    log_step(9, "启动实时显示 (pygame)")
    
    import carla
    import pygame
    import numpy as np
    import cv2
    
    # 初始化pygame
    pygame.init()
    
    # 设置显示窗口
    display_width = 800
    display_height = 600
    display = pygame.display.set_mode((display_width, display_height))
    pygame.display.set_caption("螺丝壳山路浓雾自动驾驶演示 - 按ESC退出")
    
    # 创建时钟
    clock = pygame.time.Clock()
    
    # 创建摄像头传感器
    blueprint_library = world.get_blueprint_library()
    camera_bp = blueprint_library.find('sensor.camera.rgb')
    camera_bp.set_attribute('image_size_x', str(display_width))
    camera_bp.set_attribute('image_size_y', str(display_height))
    camera_bp.set_attribute('fov', '110')
    
    # 设置摄像头位置（车辆前方）
    camera_transform = carla.Transform(
        carla.Location(x=1.6, z=1.7)  # 车辆前方1.6米，高度1.7米
    )
    
    camera = world.spawn_actor(camera_bp, camera_transform, attach_to=vehicle)
    
    # 图像数据存储
    image_surface = None
    
    def process_image(image):
        """处理摄像头图像"""
        nonlocal image_surface
        
        # 转换为numpy数组
        array = np.frombuffer(image.raw_data, dtype=np.dtype("uint8"))
        array = np.reshape(array, (image.height, image.width, 4))
        array = array[:, :, :3]  # 去掉alpha通道
        array = array[:, :, ::-1]  # BGR -> RGB
        
        # 转换为pygame surface
        image_surface = pygame.surfarray.make_surface(array.swapaxes(0, 1))
    
    # 注册图像回调
    camera.listen(process_image)
    
    log_success("pygame窗口已创建")
    log_info("控制说明:")
    log_info("  ESC - 退出程序")
    log_info("  窗口关闭按钮 - 退出程序")
    
    running = True
    font = pygame.font.Font(None, 36)
    
    try:
        while running:
            # 处理事件
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        running = False
            
            # 更新显示
            if image_surface:
                display.blit(image_surface, (0, 0))
                
                # 显示速度信息
                velocity = vehicle.get_velocity()
                speed = 3.6 * np.sqrt(velocity.x**2 + velocity.y**2 + velocity.z**2)  # km/h
                speed_text = font.render(f"Speed: {speed:.1f} km/h", True, (255, 255, 255))
                display.blit(speed_text, (10, 10))
                
                # 显示提示文字
                hint_text = font.render("Press ESC to exit", True, (255, 255, 255))
                display.blit(hint_text, (10, display_height - 40))
            else:
                # 等待图像
                display.fill((0, 0, 0))
                waiting_text = font.render("Waiting for camera...", True, (255, 255, 255))
                text_rect = waiting_text.get_rect(center=(display_width//2, display_height//2))
                display.blit(waiting_text, text_rect)
            
            pygame.display.flip()
            clock.tick(30)  # 限制30 FPS
            
    except Exception as e:
        log_error(f"显示循环出错: {e}")
        traceback.print_exc()
    
    finally:
        # 清理资源
        log_info("清理资源...")
        camera.stop()
        camera.destroy()
        pygame.quit()
        log_success("显示窗口已关闭")

# 主函数
def main():
    """主函数"""
    print("\n" + "="*60)
    print("  螺丝壳山路浓雾自动驾驶演示 - Final Run")
    print("  CARLA 0.9.13")
    print("="*60 + "\n")
    
    # 步骤1: 环境准备
    if not check_carla_environment():
        sys.exit(1)
    
    if not check_and_install_dependencies():
        sys.exit(1)
    
    # 步骤2: 裁剪地图
    if not clip_osm_map():
        log_error("地图裁剪失败，程序退出")
        sys.exit(1)
    
    # 步骤3: 转换地图
    if not convert_osm_to_xodr():
        log_error("地图转换失败，程序退出")
        sys.exit(1)
    
    # 步骤4: 启动服务器
    if not start_carla_server():
        log_error("服务器启动失败，程序退出")
        sys.exit(1)
    
    # 步骤5: 加载地图
    world = load_map()
    if world is None:
        log_error("地图加载失败，程序退出")
        sys.exit(1)
    
    # 步骤6: 设置天气
    set_weather(world)
    
    # 步骤7: 生成车流
    spawn_traffic()
    
    # 步骤8: 生成自车
    vehicle = spawn_ego_vehicle(world)
    if vehicle is None:
        log_error("自车生成失败，程序退出")
        sys.exit(1)
    
    # 给车辆一些时间稳定
    time.sleep(2)
    
    # 步骤9: 实时显示
    try:
        run_display_loop(world, vehicle)
    except Exception as e:
        log_error(f"显示循环异常: {e}")
    
    # 清理
    log_step(10, "清理资源")
    try:
        if vehicle:
            vehicle.destroy()
            log_success("车辆已销毁")
    except:
        pass
    
    log_success("程序正常退出")
    print("\n" + "="*60)
    print("  感谢使用！")
    print("="*60 + "\n")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n用户中断，程序退出")
        sys.exit(0)
    except Exception as e:
        log_error(f"未处理的异常: {e}")
        traceback.print_exc()
        sys.exit(1)