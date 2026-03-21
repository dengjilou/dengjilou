#!/usr/bin/env python3
"""
螺丝壳地图深度诊断与修复脚本
"""

import os
import sys
import xml.etree.ElementTree as ET
import traceback
import csv
import math
from datetime import datetime

# 添加CARLA PythonAPI路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import carla
import osmium

class OSMHandler(osmium.SimpleHandler):
    """OSM数据处理器"""
    def __init__(self, bbox):
        super(OSMHandler, self).__init__()
        self.bbox = bbox
        self.ways = []
        self.nodes = {}
    
    def node(self, n):
        """处理节点"""
        lon = float(n.location.lon)
        lat = float(n.location.lat)
        if (self.bbox[0] <= lon <= self.bbox[2] and 
            self.bbox[1] <= lat <= self.bbox[3]):
            self.nodes[n.id] = (lon, lat)
    
    def way(self, w):
        """处理道路"""
        # 检查道路类型
        highway = None
        for tag in w.tags:
            if tag.k == 'highway':
                highway = tag.v
                break
        
        if highway:
            # 检查是否有足够的节点
            if len(w.nodes) >= 2:
                # 检查是否至少有一个节点在bbox内
                has_node_in_bbox = False
                for node_ref in w.nodes:
                    if node_ref.ref in self.nodes:
                        has_node_in_bbox = True
                        break
                
                if has_node_in_bbox:
                    self.ways.append(w)

def check_environment():
    """检查环境兼容性"""
    print("=== 环境兼容性检查 ===")
    
    try:
        # 连接到CARLA服务器
        client = carla.Client('localhost', 2000)
        client.set_timeout(30.0)
        version = client.get_version()
        print(f"CARLA版本: {version}")
        
        # 检查Python依赖
        print(f"Python版本: {sys.version}")
        print(f"CARLA库版本: {carla.__version__}")
        
        return True, version
    except Exception as e:
        print(f"环境检查失败: {e}")
        return False, None

def diagnose_xodr(xodr_file):
    """诊断XODR文件"""
    print(f"=== 地图文件深度诊断: {xodr_file} ===")
    
    try:
        # 检查文件是否存在
        if not os.path.exists(xodr_file):
            print(f"文件不存在: {xodr_file}")
            return False, "文件不存在"
        
        # 获取文件大小
        file_size = os.path.getsize(xodr_file)
        print(f"文件大小: {file_size} 字节")
        
        # 解析XML
        tree = ET.parse(xodr_file)
        root = tree.getroot()
        print(f"根元素: {root.tag}")
        
        # 提取道路信息
        roads = root.findall('.//road')
        print(f"道路数量: {len(roads)}")
        
        # 输出前5条道路的信息
        print("\n前5条道路信息:")
        for i, road in enumerate(roads[:5]):
            road_id = road.get('id')
            print(f"\n道路 {i+1}, ID: {road_id}")
            
            # 解析planView
            plan_view = road.find('planView')
            if plan_view:
                geometries = plan_view.findall('geometry')
                print(f"  几何段数量: {len(geometries)}")
                
                for j, geometry in enumerate(geometries):
                    geo_type = geometry.get('type')
                    s = geometry.get('s')
                    x = geometry.get('x')
                    y = geometry.get('y')
                    hdg = geometry.get('hdg')
                    length = geometry.get('length')
                    
                    # 检查曲率
                    curvature = None
                    line = geometry.find('line')
                    arc = geometry.find('arc')
                    spiral = geometry.find('spiral')
                    
                    if arc:
                        curvature = arc.get('curvature')
                    elif spiral:
                        curvature = spiral.get('curvStart')
                    
                    print(f"  几何段 {j+1}:")
                    print(f"    类型: {geo_type}")
                    print(f"    起点: (x={x}, y={y})")
                    print(f"    方向: {hdg}")
                    print(f"    长度: {length}")
                    if curvature:
                        print(f"    曲率: {curvature}")
            
            # 检查elevationProfile
            elevation_profile = road.find('elevationProfile')
            if elevation_profile:
                print("  存在高程 profile")
            
            # 检查lateralProfile
            lateral_profile = road.find('lateralProfile')
            if lateral_profile:
                print("  存在横向 profile")
        
        # 生成诊断报告
        with open('xodr_diagnostic_report.txt', 'w', encoding='utf-8') as f:
            f.write(f"# XODR诊断报告\n")
            f.write(f"日期: {datetime.now()}\n")
            f.write(f"文件: {xodr_file}\n")
            f.write(f"文件大小: {file_size} 字节\n")
            f.write(f"根元素: {root.tag}\n")
            f.write(f"道路数量: {len(roads)}\n\n")
            
            f.write("## 道路详细信息\n")
            for i, road in enumerate(roads):
                road_id = road.get('id')
                f.write(f"\n### 道路 {i+1}, ID: {road_id}\n")
                
                plan_view = road.find('planView')
                if plan_view:
                    geometries = plan_view.findall('geometry')
                    f.write(f"几何段数量: {len(geometries)}\n")
                    
                    has_curve = False
                    for j, geometry in enumerate(geometries):
                        geo_type = geometry.get('type')
                        s = geometry.get('s')
                        x = geometry.get('x')
                        y = geometry.get('y')
                        hdg = geometry.get('hdg')
                        length = geometry.get('length')
                        
                        curvature = None
                        arc = geometry.find('arc')
                        spiral = geometry.find('spiral')
                        
                        if arc:
                            curvature = arc.get('curvature')
                            has_curve = True
                        elif spiral:
                            curvature = spiral.get('curvStart')
                            has_curve = True
                        
                        f.write(f"几何段 {j+1}: 类型={geo_type}, 起点=({x}, {y}), 长度={length}")
                        if curvature:
                            f.write(f", 曲率={curvature}")
                        f.write("\n")
                    
                    if has_curve:
                        f.write("结论: 包含弯道\n")
                    else:
                        f.write("结论: 全为直线\n")
        
        print("\n诊断报告已生成: xodr_diagnostic_report.txt")
        return True, "诊断完成"
        
    except Exception as e:
        print(f"诊断失败: {e}")
        traceback.print_exc()
        return False, str(e)

def clip_osm(bbox, input_osm, output_osm):
    """裁剪OSM数据"""
    print(f"=== 裁剪OSM数据: {input_osm} ===")
    print(f"裁剪范围: {bbox}")
    
    try:
        handler = OSMHandler(bbox)
        handler.apply_file(input_osm)
        
        print(f"找到 {len(handler.nodes)} 个节点")
        print(f"找到 {len(handler.ways)} 条道路")
        
        # 生成新的OSM文件
        with osmium.SimpleWriter(output_osm) as writer:
            # 写入节点
            for node_id, (lon, lat) in handler.nodes.items():
                writer.node(node_id, lat, lon)
            
            # 写入道路
            for way in handler.ways:
                writer.way(way)
        
        print(f"裁剪完成: {output_osm}")
        return True
    except Exception as e:
        print(f"裁剪失败: {e}")
        traceback.print_exc()
        return False

def regenerate_map(osm_file, output_xodr):
    """重新生成地图"""
    print(f"=== 重新生成地图: {output_xodr} ===")
    
    try:
        # 连接到CARLA服务器
        client = carla.Client('localhost', 2000)
        client.set_timeout(30.0)
        
        # 尝试不同的转换参数
        params_list = [
            {
                'name': '默认参数',
                'smooth_junctions': True,
                'vertex_distance': 1.0,
                'max_road_length': 50.0
            },
            {
                'name': '高分辨率',
                'smooth_junctions': True,
                'vertex_distance': 0.5,
                'max_road_length': 25.0
            },
            {
                'name': '无平滑',
                'smooth_junctions': False,
                'vertex_distance': 1.0,
                'max_road_length': 50.0
            }
        ]
        
        for params in params_list:
            print(f"\n尝试参数: {params['name']}")
            
            try:
                # 设置转换参数
                settings = carla.Osm2OdrSettings()
                settings.set_osm_way_types(["primary", "secondary", "tertiary", "unclassified", "residential"])
                settings.elevation_layer_height = 1.0
                settings.default_lane_width = 3.5
                settings.generate_traffic_lights = False
                settings.smooth_junctions = params['smooth_junctions']
                settings.vertex_distance = params['vertex_distance']
                settings.max_road_length = params['max_road_length']
                
                # 转换OSM到OpenDRIVE
                xodr_content = client.generate_opendrive(osm_file, settings)
                
                # 保存到文件
                with open(output_xodr, 'w', encoding='utf-8') as f:
                    f.write(xodr_content)
                
                print(f"地图生成成功: {output_xodr}")
                print(f"使用参数: {params}")
                return True
                
            except Exception as e:
                print(f"参数组合失败: {e}")
                continue
        
        return False
    except Exception as e:
        print(f"重新生成失败: {e}")
        traceback.print_exc()
        return False

def create_simple_load_test():
    """创建简化版加载测试脚本"""
    test_script = """
#!/usr/bin/env python3
"""
简化版地图加载测试脚本
"""

import os
import sys
import traceback

# 添加CARLA PythonAPI路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import carla

def main():
    """主函数"""
    try:
        # 连接到CARLA服务器
        print("连接到CARLA服务器...")
        client = carla.Client('localhost', 2000)
        client.set_timeout(30.0)
        
        # 加载地图
        print("加载user_road.xodr...")
        xodr_file = 'user_road.xodr'
        if not os.path.exists(xodr_file):
            print(f"文件不存在: {xodr_file}")
            return
        
        # 读取XODR内容
        with open(xodr_file, 'r', encoding='utf-8') as f:
            xodr_content = f.read()
        
        # 加载地图
        world = client.generate_opendrive_world(xodr_content)
        print("地图加载成功!")
        
        # 获取生成点
        spawn_points = world.get_map().get_spawn_points()
        print(f"找到 {len(spawn_points)} 个生成点")
        print("前5个生成点:")
        for i, spawn_point in enumerate(spawn_points[:5]):
            print(f"  {i+1}: {spawn_point.location}")
        
        # 获取waypoint
        print("\n前10个waypoint:")
        waypoints = []
        if spawn_points:
            start_location = spawn_points[0].location
            waypoint = world.get_map().get_waypoint(start_location)
            waypoints.append(waypoint)
            
            for i in range(9):
                next_waypoints = waypoint.next(5.0)
                if next_waypoints:
                    waypoint = next_waypoints[0]
                    waypoints.append(waypoint)
                else:
                    break
        
        for i, wp in enumerate(waypoints):
            print(f"  {i+1}: {wp.transform.location}")
        
        # 检查y坐标是否有变化
        y_coords = [wp.transform.location.y for wp in waypoints]
        if len(set(y_coords)) > 1:
            print("\n✓ 成功: waypoint的y坐标有变化，地图有弯道")
        else:
            print("\n✗ 失败: waypoint的y坐标无变化，地图可能是直线")
        
    except Exception as e:
        print(f"错误: {e}")
        traceback.print_exc()

if __name__ == '__main__':
    main()
"""
    
    with open('simple_load_test.py', 'w', encoding='utf-8') as f:
        f.write(test_script)
    
    print("创建简化版加载测试脚本: simple_load_test.py")

def run_load_test():
    """运行加载测试"""
    print("=== 运行简化版加载测试 ===")
    
    try:
        # 运行测试脚本
        import subprocess
        result = subprocess.run([sys.executable, 'simple_load_test.py'], 
                              capture_output=True, text=True)
        
        print("测试输出:")
        print(result.stdout)
        
        if result.stderr:
            print("错误输出:")
            print(result.stderr)
        
        return result.returncode == 0
    except Exception as e:
        print(f"测试运行失败: {e}")
        return False

def main():
    """主函数"""
    print("螺丝壳地图深度诊断与修复")
    print("=" * 50)
    
    # 1. 环境兼容性检查
    env_ok, carla_version = check_environment()
    
    # 2. 地图文件深度诊断
    xodr_file = 'user_road.xodr'
    diagnose_ok, diagnose_msg = diagnose_xodr(xodr_file)
    
    # 3. 重新生成更精确的螺丝壳地图
    regenerate_ok = False
    if not diagnose_ok or "全为直线" in diagnose_msg:
        print("\n=== 重新生成地图 ===")
        
        # 定义螺丝壳核心区域的bbox
        # 经度107.53-107.56，纬度26.25-26.27
        bbox = [107.53, 26.25, 107.56, 26.27]
        
        # 裁剪OSM
        input_osm = 'guizhou-260312.osm.pbf'
        output_osm = 'screw_shell_core.osm.pbf'
        clip_ok = clip_osm(bbox, input_osm, output_osm)
        
        if clip_ok:
            # 备份原地图
            if os.path.exists(xodr_file):
                backup_file = 'user_road_backup.xodr'
                os.rename(xodr_file, backup_file)
                print(f"已备份原地图到: {backup_file}")
            
            # 重新生成地图
            regenerate_ok = regenerate_map(output_osm, xodr_file)
    
    # 4. 创建并运行简化版加载测试
    create_simple_load_test()
    load_test_ok = run_load_test()
    
    # 5. 生成最终报告
    with open('FIX_RESULT.md', 'w', encoding='utf-8') as f:
        f.write("# 螺丝壳地图修复结果\n")
        f.write(f"日期: {datetime.now()}\n")
        f.write(f"CARLA版本: {carla_version}\n\n")
        
        f.write("## 环境检查\n")
        f.write(f"状态: {'成功' if env_ok else '失败'}\n\n")
        
        f.write("## 地图诊断\n")
        f.write(f"状态: {'成功' if diagnose_ok else '失败'}\n")
        f.write(f"诊断结果: {diagnose_msg}\n\n")
        
        f.write("## 地图重新生成\n")
        f.write(f"状态: {'成功' if regenerate_ok else '失败'}\n