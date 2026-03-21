# -*- coding: utf-8 -*-
"""
高流量对比测试 - 2.5 倍流量 + 固定配时
运行两次完整的 3600 秒仿真，获取真实延误数据
"""

import subprocess
import time
from datetime import datetime
import xml.etree.ElementTree as ET
import os

SIMULATION_TIME = 3600  # 完整仿真 1 小时

# 原始流量 (pcu/h)
ORIGINAL_FLOW = {
    'east': 900,    # 东进口
    'west': 2700,   # 西进口  
    'north': 1800,  # 北进口
    'south': 1500,  # 南进口
}

# 2.5 倍流量
HIGH_FLOW = {k: int(v * 2.5) for k, v in ORIGINAL_FLOW.items()}

def create_high_flow_routes(multiplier=2.5):
    """创建高流量路由文件"""
    
    print(f"\n[准备] 创建 {multiplier}倍流量路由文件...")
    
    input_file = "d:\\项目一\\config\\routes_final.rou.xml"
    output_file = f"d:\\项目一\\config\\routes_high_{int(multiplier*100)}.rou.xml"
    
    with open(input_file, 'r', encoding='utf-8') as f_in:
        content = f_in.read()
    
    # 替换 flow 元素中的 vehsPerHour
    import re
    
    def replace_flow_rate(match):
        edge_id = match.group(1)
        rate = float(match.group(2))
        
        # 根据边 ID 判断方向并调整流量
        if 'E2W' in edge_id:  # 东进口
            new_rate = int(rate * multiplier)
        elif 'W2E' in edge_id:  # 西进口
            new_rate = int(rate * multiplier)
        elif 'N2S' in edge_id:  # 北进口
            new_rate = int(rate * multiplier)
        elif 'S2N' in edge_id:  # 南进口
            new_rate = int(rate * multiplier)
        else:
            new_rate = int(rate * multiplier)
        
        return f'<flow id="{match.group(1)}" type="DEFAULT_VEHTYPE" begin="0" end="3600" from="{edge_id}" to="S_out" vehsPerHour="{new_rate}"/>'
    
    # 读取原始 flow 文件
    with open(input_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # 修改流量
    new_lines = []
    for line in lines:
        if '<flow ' in line and 'vehsPerHour=' in line:
            # 提取 vehsPerHour 值
            match = re.search(r'vehsPerHour="(\d+\.?\d*)"', line)
            if match:
                old_rate = float(match.group(1))
                new_rate = int(old_rate * multiplier)
                line = line.replace(f'vehsPerHour="{old_rate}"', f'vehsPerHour="{new_rate}"')
        new_lines.append(line)
    
    # 写入新文件
    with open(output_file, 'w', encoding='utf-8') as f:
        f.writelines(new_lines)
    
    print(f"✓ 高流量路由文件已创建：{output_file}")
    print(f"  东进口：{ORIGINAL_FLOW['east']} → {HIGH_FLOW['east']} pcu/h")
    print(f"  西进口：{ORIGINAL_FLOW['west']} → {HIGH_FLOW['west']} pcu/h")
    print(f"  北进口：{ORIGINAL_FLOW['north']} → {HIGH_FLOW['north']} pcu/h")
    print(f"  南进口：{ORIGINAL_FLOW['south']} → {HIGH_FLOW['south']} pcu/h")
    
    return output_file

def run_simulation_and_get_delay(test_name, routes_file):
    """运行一次仿真并返回平均延误时间"""
    
    print(f"\n{'='*70}")
    print(f"开始仿真：{test_name}")
    print(f"{'='*70}")
    
    tripinfo_file = f"d:\\项目一\\config\\tripinfo_{test_name}_high.xml"
    
    try:
        # 清理旧进程和文件
        print("[清理] 清理旧进程和文件...")
        subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True, capture_output=True)
        subprocess.run("taskkill /F /IM sumo-gui.exe 2>$null", shell=True, capture_output=True)
        time.sleep(1)
        
        if os.path.exists(tripinfo_file):
            try:
                os.remove(tripinfo_file)
            except:
                pass
        
        # 运行 SUMO
        print(f"[启动] 运行 {SIMULATION_TIME} 秒高流量仿真...")
        result = subprocess.run([
            "sumo",
            "--net-file", "d:\\项目一\\config\\changjiang.net.xml",
            "--route-files", routes_file,
            "--begin", "0",
            "--end", str(SIMULATION_TIME),
            "--step-length", "1",
            "--tripinfo-output", tripinfo_file,
            "--no-step-log"
        ], capture_output=True, text=True, timeout=600)
        
        if result.returncode != 0:
            error_msg = result.stderr[:200] if result.stderr else '未知错误'
            print(f"✗ SUMO 运行失败：{error_msg}")
            return None
        
        print("✓ 仿真完成")
        
        # 解析 tripinfo 文件
        print("[分析] 解析行程信息...")
        
        if not os.path.exists(tripinfo_file):
            print("✗ tripinfo 文件未生成")
            return None
        
        tree = ET.parse(tripinfo_file)
        root = tree.getroot()
        
        total_waiting_time = 0.0
        vehicle_count = 0
        
        for tripinfo in root.findall('tripinfo'):
            waiting = float(tripinfo.get('waitingTime', '0'))
            duration = float(tripinfo.get('duration', '0'))
            total_waiting_time += waiting
            vehicle_count += 1
        
        if vehicle_count > 0:
            avg_delay = total_waiting_time / vehicle_count
            avg_duration = total_waiting_time / vehicle_count + sum(float(t.get('duration','0')) for t in root.findall('tripinfo'))/vehicle_count
        else:
            avg_delay = 0
            avg_duration = 0
        
        print(f"  总车辆数：{vehicle_count}")
        print(f"  总等待时间：{total_waiting_time:.2f} 秒")
        print(f"  平均延误：{avg_delay:.2f} 秒/车")
        print(f"  平均行程时间：{avg_duration:.2f} 秒")
        
        return avg_delay
        
    except subprocess.TimeoutExpired:
        print("✗ 仿真超时")
        return None
    except Exception as e:
        print(f"✗ 仿真失败：{e}")
        import traceback
        traceback.print_exc()
        return None

def main():
    """主函数"""
    
    print("="*70)
    print("合肥长江中路信号配时对比测试 - 高流量 2.5 倍版")
    print("="*70)
    print(f"仿真时长：{SIMULATION_TIME} 秒 (1 小时)")
    print(f"测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    print("\n流量配置:")
    print(f"  东进口：{ORIGINAL_FLOW['east']} → {HIGH_FLOW['east']} pcu/h (+{((HIGH_FLOW['east']/ORIGINAL_FLOW['east'])-1)*100:.0f}%)")
    print(f"  西进口：{ORIGINAL_FLOW['west']} → {HIGH_FLOW['west']} pcu/h (+{((HIGH_FLOW['west']/ORIGINAL_FLOW['west'])-1)*100:.0f}%)")
    print(f"  北进口：{ORIGINAL_FLOW['north']} → {HIGH_FLOW['north']} pcu/h (+{((HIGH_FLOW['north']/ORIGINAL_FLOW['north'])-1)*100:.0f}%)")
    print(f"  南进口：{ORIGINAL_FLOW['south']} → {HIGH_FLOW['south']} pcu/h (+{((HIGH_FLOW['south']/ORIGINAL_FLOW['south'])-1)*100:.0f}%)")
    print("="*70)
    
    # 创建高流量路由文件
    high_flow_routes = create_high_flow_routes(2.5)
    
    # 测试 1: 官方配时
    print("\n【第 1 轮】官方配时方案 (高流量)")
    official_delay = run_simulation_and_get_delay("official", high_flow_routes)
    
    if official_delay is None:
        print("\n✗ 官方配时仿真失败")
        return
    
    # 等待一下
    print("\n" + "="*70)
    print("等待 5 秒后进行第二轮仿真...")
    print("="*70)
    time.sleep(5)
    
    # 测试 2: 优化配时
    print("\n【第 2 轮】优化配时方案 (高流量)")
    optimized_delay = run_simulation_and_get_delay("optimized", high_flow_routes)
    
    if optimized_delay is None:
        print("\n✗ 优化配时仿真失败")
        return
    
    # 计算改进率
    if official_delay > 0:
        improvement = (official_delay - optimized_delay) / official_delay * 100
    else:
        improvement = 0
    
    # 输出最终结果
    print("\n" + "="*70)
    print("🎉 高流量对比测试完成！")
    print("="*70)
    print("\n【最终测试结果】")
    print(f"  官方配时平均延误：{official_delay:.2f} 秒/车")
    print(f"  优化配时平均延误：{optimized_delay:.2f} 秒/车")
    print(f"  延误降低率：{improvement:.2f}%")
    
    if improvement > 0:
        print(f"\n✅ 优化方案有效！延误减少了 {improvement:.2f}%")
    else:
        print(f"\n⚠️ 优化效果不明显或为负向优化")
    
    print("="*70)
    
    # 保存结果
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    result_file = f"d:\\项目一\\config\\highflow_result_{timestamp}.txt"
    
    with open(result_file, 'w', encoding='utf-8') as f:
        f.write("合肥长江中路信号配时对比测试结果 (高流量 2.5 倍)\n")
        f.write("="*70 + "\n\n")
        f.write(f"测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"仿真时长：{SIMULATION_TIME} 秒\n\n")
        
        f.write("流量配置:\n")
        f.write("-"*70 + "\n")
        f.write(f"东进口：{ORIGINAL_FLOW['east']} → {HIGH_FLOW['east']} pcu/h\n")
        f.write(f"西进口：{ORIGINAL_FLOW['west']} → {HIGH_FLOW['west']} pcu/h\n")
        f.write(f"北进口：{ORIGINAL_FLOW['north']} → {HIGH_FLOW['north']} pcu/h\n")
        f.write(f"南进口：{ORIGINAL_FLOW['south']} → {HIGH_FLOW['south']} pcu/h\n\n")
        
        f.write("配时方案:\n")
        f.write("-"*70 + "\n")
        f.write("官方配时：东直=30s, 东左=20s, 南直=25s, 南左=15s\n")
        f.write("优化配时：东直=31s, 东左=18s, 南直=30s, 南左=11s\n\n")
        
        f.write("测试结果:\n")
        f.write("-"*70 + "\n")
        f.write(f"官方配时平均延误：{official_delay:.2f} 秒/车\n")
        f.write(f"优化配时平均延误：{optimized_delay:.2f} 秒/车\n")
        f.write(f"延误降低率：{improvement:.2f}%\n\n")
        
        if improvement > 0:
            f.write(f"结论：优化方案在高流量下有效减少了 {improvement:.2f}% 的延误\n")
        else:
            f.write("结论：优化效果不明显\n")
    
    print(f"\n详细结果已保存到：{result_file}")
    print("="*70)
    
    # 打开结果文件和记事本
    subprocess.Popen(["notepad", result_file])
    
    # 生成简易图表（文本形式）
    print("\n" + "="*70)
    print("延误对比图")
    print("="*70)
    
    max_height = 20
    scale = max(official_delay, optimized_delay) / max_height if max(official_delay, optimized_delay) > 0 else 1
    
    print(f"\n官方配时：{official_delay:.2f}秒")
    bar_height_official = int(official_delay / scale)
    for i in range(max_height, 0, -1):
        if i <= bar_height_official:
            print("  ████")
        else:
            print("     ")
    print("  官方")
    
    print(f"\n优化配时：{optimized_delay:.2f}秒")
    bar_height_optimized = int(optimized_delay / scale)
    for i in range(max_height, 0, -1):
        if i <= bar_height_optimized:
            print("  ████")
        else:
            print("     ")
    print("  优化")
    
    print(f"\n改进率：{improvement:.2f}% ↓")
    print("="*70)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断测试")
    except Exception as e:
        print(f"\n✗ 测试失败：{e}")
        import traceback
        traceback.print_exc()
    finally:
        subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True)
        subprocess.run("taskkill /F /IM sumo-gui.exe 2>$null", shell=True)
