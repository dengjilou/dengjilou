#!/usr/bin/env python3
"""
环境验证脚本 check_env.py
功能：验证 CARLA 0.9.13 环境是否就绪，用于运行螺丝壳山路视频
"""

import os
import sys
import subprocess
import socket
import time

# 搜索文件的函数
def search_files():
    """在 D:\ 和 D:\Carla_0.9.13 及其子目录下搜索关键文件"""
    files_to_search = [
        "guizhou-260312.osm.pbf",
        "final_path.csv",
        "user_road.xodr"
    ]
    
    search_paths = ["D:\", "D:\Carla_0.9.13"]
    results = {}
    
    for file_name in files_to_search:
        found_paths = []
        for search_path in search_paths:
            if os.path.exists(search_path):
                for root, dirs, files in os.walk(search_path):
                    if file_name in files:
                        found_paths.append(os.path.join(root, file_name))
        results[file_name] = found_paths
    
    return results

# 检查 conda 环境
def check_conda_env():
    """检查 conda 环境是否存在"""
    try:
        # 运行 conda env list 命令
        result = subprocess.run(
            [sys.executable, "-m", "conda", "env", "list"],
            capture_output=True,
            text=True,
            timeout=10
        )
        
        # 检查是否存在 carla_0.9.13 环境
        if "carla_0.9.13" in result.stdout:
            return True
        else:
            return False
    except Exception as e:
        return False

# 检查 Python 版本
def check_python_version():
    """检查 Python 版本是否 ≥3.7"""
    version = sys.version_info
    return version.major >= 3 and version.minor >= 7

# 检查 carla 模块
def check_carla_module():
    """检查能否导入 carla 模块"""
    try:
        import carla
        return True
    except ImportError:
        return False

# 测试 CARLA 服务器连接
def test_carla_connection():
    """尝试连接本地 CARLA 服务器"""
    try:
        # 先检查端口是否开放
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        result = sock.connect_ex(("localhost", 2000))
        sock.close()
        
        if result != 0:
            return False, "服务器未启动"
        
        # 连接成功，获取版本
        import carla
        client = carla.Client("localhost", 2000)
        client.set_timeout(10.0)
        world = client.get_world()
        version = client.get_server_version()
        return True, version
    except Exception as e:
        return False, str(e)

# 检查依赖库
def check_dependencies():
    """检查所需的 Python 库是否已安装"""
    dependencies = [
        "numpy",
        "opencv-python",
        "matplotlib",
        "osmium"  # 可选
    ]
    
    missing = []
    for dep in dependencies:
        try:
            __import__(dep)
        except ImportError:
            missing.append(dep)
    
    return missing

# 测试地图加载
def test_map_loading(user_road_path):
    """测试地图加载能力"""
    try:
        import carla
        client = carla.Client("localhost", 2000)
        client.set_timeout(10.0)
        
        if user_road_path:
            # 尝试加载自定义地图
            world = client.load_world("user_road")
            map = world.get_map()
            spawn_points = map.get_spawn_points()
            waypoints = map.generate_waypoints(1.0)
            # 统计道路数量（通过waypoint的road_id）
            road_ids = set()
            for wp in waypoints:
                road_ids.add(wp.road_id)
            return True, f"自定义地图加载成功，道路数量：{len(road_ids)}，生成点数量：{len(spawn_points)}"
        else:
            # 尝试加载 Town05
            world = client.load_world("Town05")
            return True, "Town05 地图加载成功"
    except Exception as e:
        return False, str(e)

# 生成报告
def generate_report(results):
    """生成环境验证报告"""
    report_lines = []
    report_lines.append("# CARLA 环境验证报告")
    report_lines.append(f"生成时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append("")
    
    # 1. 关键文件检查
    report_lines.append("## 1. 关键文件检查")
    files = results["files"]
    for file_name, paths in files.items():
        if paths:
            report_lines.append(f"✓ {file_name} 找到:")
            for path in paths:
                report_lines.append(f"  - {path}")
        else:
            report_lines.append(f"✗ {file_name} 未找到")
    report_lines.append("")
    
    # 2. Python 环境检查
    report_lines.append("## 2. Python 环境检查")
    report_lines.append(f"Python 版本: {sys.version}")
    report_lines.append(f"Python 版本 ≥3.7: {'✓' if results['python_version'] else '✗'}")
    report_lines.append(f"conda 环境 carla_0.9.13 存在: {'✓' if results['conda_env'] else '✗'}")
    report_lines.append(f"carla 模块可导入: {'✓' if results['carla_module'] else '✗'}")
    report_lines.append("")
    
    # 3. CARLA 服务器连接
    report_lines.append("## 3. CARLA 服务器连接")
    if results['carla_connection'][0]:
        report_lines.append(f"✓ 连接成功")
        report_lines.append(f"服务器版本: {results['carla_connection'][1]}")
    else:
        report_lines.append(f"✗ 连接失败: {results['carla_connection'][1]}")
    report_lines.append("")
    
    # 4. 依赖库检查
    report_lines.append("## 4. 依赖库检查")
    if results['dependencies']:
        report_lines.append("✗ 缺少以下库:")
        for dep in results['dependencies']:
            report_lines.append(f"  - {dep}")
        report_lines.append("安装命令:")
        report_lines.append("  conda activate carla_0.9.13")
        report_lines.append(f"  pip install {' '.join(results['dependencies'])}")
    else:
        report_lines.append("✓ 所有依赖库已安装")
    report_lines.append("")
    
    # 5. 地图加载测试
    report_lines.append("## 5. 地图加载测试")
    if results['map_loading'][0]:
        report_lines.append(f"✓ {results['map_loading'][1]}")
    else:
        report_lines.append(f"✗ 地图加载失败: {results['map_loading'][1]}")
    report_lines.append("")
    
    # 6. 总结与建议
    report_lines.append("## 6. 总结与建议")
    all_ready = True
    issues = []
    
    # 检查关键文件
    if not files["final_path.csv"]:
        all_ready = False
        issues.append("缺少 final_path.csv 文件")
    
    # 检查 Python 环境
    if not results['python_version']:
        all_ready = False
        issues.append("Python 版本低于 3.7")
    if not results['conda_env']:
        all_ready = False
        issues.append("conda 环境 carla_0.9.13 不存在")
    if not results['carla_module']:
        all_ready = False
        issues.append("carla 模块未安装")
    
    # 检查服务器连接
    if not results['carla_connection'][0]:
        all_ready = False
        issues.append("CARLA 服务器未启动")
    
    # 检查依赖
    if results['dependencies']:
        all_ready = False
        issues.append("缺少依赖库")
    
    # 检查地图加载
    if not results['map_loading'][0]:
        all_ready = False
        issues.append("地图加载失败")
    
    if all_ready:
        report_lines.append("✓ 所有环境就绪，可以继续跑螺丝壳视频")
    else:
        report_lines.append("✗ 环境存在问题，需要解决以下事项:")
        for issue in issues:
            report_lines.append(f"  - {issue}")
        
        # 给出具体建议
        if not files["final_path.csv"]:
            report_lines.append("  建议：请联系卖家获取 final_path.csv 文件")
        if not results['conda_env']:
            report_lines.append("  建议：创建 conda 环境：conda create -n carla_0.9.13 python=3.7")
        if not results['carla_module']:
            report_lines.append("  建议：安装 carla 模块：pip install <path_to_carla.whl>")
        if not results['carla_connection'][0]:
            report_lines.append("  建议：启动 CARLA 服务器：运行 CarlaUE4.exe")
    
    # 写入报告文件
    report_path = "env_report.txt"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))
    
    return report_lines, report_path

# 主函数
def main():
    print("开始环境验证...")
    
    # 1. 搜索关键文件
    print("1. 搜索关键文件...")
    files = search_files()
    
    # 2. 检查 Python 环境
    print("2. 检查 Python 环境...")
    python_version = check_python_version()
    conda_env = check_conda_env()
    carla_module = check_carla_module()
    
    # 3. 测试 CARLA 服务器连接
    print("3. 测试 CARLA 服务器连接...")
    carla_connection = test_carla_connection()
    
    # 4. 检查依赖库
    print("4. 检查依赖库...")
    dependencies = check_dependencies()
    
    # 5. 测试地图加载
    print("5. 测试地图加载...")
    user_road_path = files["user_road.xodr"][0] if files["user_road.xodr"] else None
    map_loading = test_map_loading(user_road_path)
    
    # 收集结果
    results = {
        "files": files,
        "python_version": python_version,
        "conda_env": conda_env,
        "carla_module": carla_module,
        "carla_connection": carla_connection,
        "dependencies": dependencies,
        "map_loading": map_loading
    }
    
    # 生成报告
    print("6. 生成报告...")
    report_lines, report_path = generate_report(results)
    
    # 打印摘要
    print("\n=== 环境验证摘要 ===")
    for line in report_lines:
        if line.startswith("✓") or line.startswith("✗") or line.startswith("## 6. 总结与建议"):
            print(line)
    
    print(f"\n详细报告已写入: {report_path}")
    print("\n请根据报告内容进行必要的调整。")

if __name__ == "__main__":
    main()
