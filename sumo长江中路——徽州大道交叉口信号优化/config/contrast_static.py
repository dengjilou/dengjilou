# -*- coding: utf-8 -*-
"""
固定配时对比测试 - 3 倍流量
使用 static 交通灯，对比官方配时和优化配时
"""

import subprocess
import time
from datetime import datetime
import xml.etree.ElementTree as ET
import os

SIMULATION_TIME = 3600  # 3600 秒

def run_static_test(name, net_file, routes_file):
    """运行静态配时仿真"""
    
    print(f"\n{'='*70}")
    print(f"开始仿真：{name}")
    print(f"{'='*70}")
    
    tripinfo_file = f"d:\\项目一\\config\\trip_{name}_static.xml"
    
    try:
        # 清理
        print("[清理] 清理旧进程和文件...")
        subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True)
        subprocess.run("taskkill /F /IM sumo-gui.exe 2>$null", shell=True)
        time.sleep(2)
        
        if os.path.exists(tripinfo_file):
            try:
                os.remove(tripinfo_file)
            except:
                pass
        
        # 运行 SUMO
        print(f"[启动] 运行 {SIMULATION_TIME}秒固定配时仿真...")
        result = subprocess.run([
            "sumo",
            "--net-file", net_file,
            "--route-files", routes_file,
            "--begin", "0",
            "--end", str(SIMULATION_TIME),
            "--step-length", "1",
            "--tripinfo-output", tripinfo_file,
            "--no-step-log"
        ], timeout=600)
        
        if result.returncode != 0:
            error_msg = result.stderr[:200] if result.stderr else '未知错误'
            print(f"✗ SUMO 运行失败：{error_msg}")
            return None, None
        
        print("✓ 仿真完成")
        
        # 解析 tripinfo
        print("[分析] 解析行程信息...")
        
        if not os.path.exists(tripinfo_file):
            print("✗ tripinfo 文件未生成")
            return None, None
        
        tree = ET.parse(tripinfo_file)
        root = tree.getroot()
        
        total_waiting = 0.0
        vehicle_count = 0
        
        for tripinfo in root.findall('tripinfo'):
            waiting = float(tripinfo.get('waitingTime', '0'))
            total_waiting += waiting
            vehicle_count += 1
        
        avg_delay = total_waiting / vehicle_count if vehicle_count > 0 else 0
        
        print(f"  ✓ 总车辆数：{vehicle_count}")
        print(f"  ✓ 总等待时间：{total_waiting:.2f} 秒")
        print(f"  ✓ 平均延误：{avg_delay:.2f} 秒/车")
        
        return avg_delay, vehicle_count
        
    except Exception as e:
        print(f"✗ 仿真失败：{e}")
        import traceback
        traceback.print_exc()
        return None, None
    
    finally:
        time.sleep(3)  # 等待文件释放
        subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True, capture_output=True)

def main():
    """主函数"""
    
    print("="*70)
    print("合肥长江中路信号配时对比测试 - 固定配时版")
    print("="*70)
    print(f"仿真时长：{SIMULATION_TIME} 秒 (1 小时)")
    print(f"测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # 路网文件
    official_net = "d:\\项目一\\config\\changjiang_official.net.xml"
    optimized_net = "d:\\项目一\\config\\changjiang_optimized.net.xml"
    routes_3x = "d:\\项目一\\config\\routes_3x.rou.xml"
    
    print("\n【配置说明】")
    print(f"  交通灯类型：static (固定配时)")
    print(f"  流量配置：3 倍 (约 18000 pcu/h)")
    print(f"  官方配时：东直=30s, 东左=20s, 南直=25s, 南左=15s")
    print(f"  优化配时：东直=31s, 东左=18s, 南直=30s, 南左=11s")
    print("="*70)
    
    # 测试 1: 官方配时
    print("\n【第 1 轮】官方配时方案 (固定配时)")
    official_delay, official_count = run_static_test("official", official_net, routes_3x)
    
    if official_delay is None:
        print("\n✗ 官方配时仿真失败")
        return
    
    # 等待
    print("\n" + "="*70)
    print("等待 5 秒后进行第二轮仿真...")
    print("="*70)
    time.sleep(5)
    
    # 测试 2: 优化配时
    print("\n【第 2 轮】优化配时方案 (固定配时)")
    optimized_delay, optimized_count = run_static_test("optimized", optimized_net, routes_3x)
    
    if optimized_delay is None:
        print("\n✗ 优化配时仿真失败")
        return
    
    # 计算改进率
    if official_delay > 0:
        improvement = (official_delay - optimized_delay) / official_delay * 100
    else:
        improvement = 0
    
    # 输出结果
    print("\n" + "="*70)
    print("🎉 对比测试完成！")
    print("="*70)
    print("\n【最终测试结果】")
    print(f"  通过车辆数：官方={official_count}辆，优化={optimized_count}辆")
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
    result_file = f"d:\\项目一\\固定配时对比结果_{timestamp}.txt"
    
    with open(result_file, 'w', encoding='utf-8') as f:
        f.write("合肥长江中路信号配时对比测试结果 (固定配时)\n")
        f.write("="*70 + "\n\n")
        f.write(f"测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"仿真时长：{SIMULATION_TIME} 秒\n\n")
        
        f.write("配置说明:\n")
        f.write("-"*70 + "\n")
        f.write("交通灯类型：static (固定配时)\n")
        f.write("流量配置：3 倍 (约 18000 pcu/h)\n\n")
        
        f.write("配时方案:\n")
        f.write("-"*70 + "\n")
        f.write("官方配时：东直=30s, 东左=20s, 南直=25s, 南左=15s (周期 102s)\n")
        f.write("优化配时：东直=31s, 东左=18s, 南直=30s, 南左=11s (周期 102s)\n\n")
        
        f.write("测试结果:\n")
        f.write("-"*70 + "\n")
        f.write(f"通过车辆数：官方={official_count}辆，优化={optimized_count}辆\n")
        f.write(f"官方配时平均延误：{official_delay:.2f} 秒/车\n")
        f.write(f"优化配时平均延误：{optimized_delay:.2f} 秒/车\n")
        f.write(f"延误降低率：{improvement:.2f}%\n\n")
        
        if improvement > 0:
            f.write(f"✅ 结论：优化方案在固定配时下有效减少了 {improvement:.2f}% 的延误\n")
        else:
            f.write("⚠️ 结论：优化效果不明显\n")
    
    print(f"\n详细结果已保存到：{result_file}")
    print("="*70)
    
    # 打开结果
    subprocess.Popen(["notepad", result_file])
    
    # 文本图表
    print("\n" + "="*70)
    print("延误对比图")
    print("="*70)
    
    max_height = 20
    scale = max(official_delay, optimized_delay, 0.01) / max_height
    
    print(f"\n官方配时：{official_delay:.2f}秒")
    bar_h_official = int(official_delay / scale)
    for i in range(max_height, 0, -1):
        print("  ████" if i <= bar_h_official else "     ")
    print("  官方")
    
    print(f"\n优化配时：{optimized_delay:.2f}秒")
    bar_h_optimized = int(optimized_delay / scale)
    for i in range(max_height, 0, -1):
        print("  ████" if i <= bar_h_optimized else "     ")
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
