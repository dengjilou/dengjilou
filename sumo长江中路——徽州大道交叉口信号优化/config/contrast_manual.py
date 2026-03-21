# -*- coding: utf-8 -*-
"""
对比测试 - 手动启动版本
第一步：手动打开 SUMO GUI
第二步：运行此脚本连接并测试
"""

import traci
import subprocess
import time
from datetime import datetime

# ==================== 配置参数 ====================
PORT = 8813
SIMULATION_TIME = 3600  # 完整仿真 1 小时

# 两种配时方案
OFFICIAL_GREEN = [30, 20, 25, 15]  # 官方配时
OPTIMIZED_GREEN = [31, 18, 30, 11]  # 优化配时

def build_phases(green_durations):
    """构建相位序列 (使用 TraCI Phase 对象)"""
    phases = []
    
    # 相位 1: 东西直行
    phases.append(traci.trafficlight.Phase(int(green_durations[0]), "GGGrrrGGGrrrGGGrrr"))
    phases.append(traci.trafficlight.Phase(3, "yyyyyyyryyyyyyyry"))
    
    # 相位 2: 东西左转
    phases.append(traci.trafficlight.Phase(int(green_durations[1]), "lllLLLlllLLLlllLLL"))
    phases.append(traci.trafficlight.Phase(3, "yyyrrryyyyyyyyyyyy"))
    
    # 相位 3: 南北直行
    phases.append(traci.trafficlight.Phase(int(green_durations[2]), "rrrGGGrrrGGGrrrGGG"))
    phases.append(traci.trafficlight.Phase(3, "rrryyyrrryyyrrryyy"))
    
    # 相位 4: 南北左转
    phases.append(traci.trafficlight.Phase(int(green_durations[3]), "LLLrrrLLLrrrLLLrrr"))
    phases.append(traci.trafficlight.Phase(3, "yyyrrryyyrrryyyrrr"))
    
    return phases

def run_test(green_times, scheme_name):
    """运行一次测试"""
    
    print(f"\n{'='*70}")
    print(f"开始测试：{scheme_name}")
    print(f"{'='*70}")
    print(f"绿灯时长：东直={green_times[0]}s, 东左={green_times[1]}s, "
          f"南直={green_times[2]}s, 南左={green_times[3]}s")
    
    try:
        # 连接已运行的 SUMO
        print("\n[连接] 正在连接到 SUMO...")
        traci.init(PORT)
        print("✓ 连接成功")
        
        # 设置信号配时
        print("[设置] 配置信号配时...")
        tls_list = traci.trafficlight.getIDList()
        if not tls_list:
            print("✗ 未找到交通灯")
            return None
        
        tls_id = tls_list[0]
        phases = build_phases(green_times)
        logic = traci.trafficlight.Logic(0, 0, len(phases), phases)
        traci.trafficlight.setProgramLogic(tls_id, logic)
        traci.trafficlight.setProgram(tls_id, 0)
        print(f"✓ 信号配时已设置 (周期={sum(green_times)+12}秒)")
        
        # 重置仿真
        print("[重置] 重新加载仿真状态...")
        traci.simulation.reload()
        
        # 运行仿真并统计数据
        print(f"[仿真] 开始 {SIMULATION_TIME} 秒仿真...")
        
        vehicle_waiting_times = {}
        total_waiting_seconds = 0
        
        step = 0
        while step < SIMULATION_TIME:
            traci.simulationStep()
            
            # 进度显示
            if step > 0 and step % 300 == 0:
                progress = step / SIMULATION_TIME * 100
                print(f"  进度：{step}/{SIMULATION_TIME} 秒 ({progress:.1f}%)")
            
            # 统计等待车辆
            vehicles = traci.vehicle.getIDList()
            for veh_id in vehicles:
                speed = traci.vehicle.getSpeed(veh_id)
                if speed < 0.1:
                    total_waiting_seconds += 1
                    if veh_id not in vehicle_waiting_times:
                        vehicle_waiting_times[veh_id] = 0
                    vehicle_waiting_times[veh_id] += 1
            
            step += 1
        
        # 计算结果
        if vehicle_waiting_times:
            total_vehicles = len(vehicle_waiting_times)
            avg_delay = total_waiting_seconds / total_vehicles
        else:
            total_vehicles = 0
            avg_delay = 0
        
        print(f"\n✓ 仿真完成")
        print(f"  总车辆数：{total_vehicles}")
        print(f"  总等待时间：{total_waiting_seconds} 秒")
        print(f"  平均延误：{avg_delay:.2f} 秒/车")
        
        return avg_delay
        
    except Exception as e:
        print(f"✗ 测试失败：{e}")
        import traceback
        traceback.print_exc()
        return None
    
    finally:
        try:
            traci.close()
        except:
            pass

def main():
    """主函数"""
    
    print("="*70)
    print("合肥长江中路信号配时对比测试 - 手动启动版")
    print("="*70)
    print(f"仿真时长：{SIMULATION_TIME} 秒 (1 小时)")
    print(f"测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    print("\n【重要提示】")
    print("请先确保 SUMO GUI 已经打开并加载了仿真！")
    print("如果没有打开，请手动运行以下命令：")
    print("  sumo-gui --net-file changjiang.net.xml --route-files routes_final_fixed.rou.xml")
    print("\n等待 5 秒后开始连接...")
    time.sleep(5)
    
    # 测试 1: 官方配时
    official_delay = run_test(OFFICIAL_GREEN, "官方配时方案")
    
    if official_delay is None:
        print("\n✗ 官方配时测试失败")
        return
    
    print("\n" + "="*70)
    print("第一轮完成！等待 10 秒后进行第二轮...")
    print("="*70)
    time.sleep(10)
    
    # 测试 2: 优化配时
    optimized_delay = run_test(OPTIMIZED_GREEN, "优化配时方案")
    
    if optimized_delay is None:
        print("\n✗ 优化配时测试失败")
        return
    
    # 计算改进率
    if official_delay > 0:
        improvement = (official_delay - optimized_delay) / official_delay * 100
    else:
        improvement = 0
    
    # 输出最终结果
    print("\n" + "="*70)
    print("🎉 对比测试完成！")
    print("="*70)
    print("\n【最终测试结果】")
    print(f"  官方配时平均延误：{official_delay:.2f} 秒/车")
    print(f"  优化配时平均延误：{optimized_delay:.2f} 秒/车")
    print(f"  延误降低率：{improvement:.2f}%")
    
    if improvement > 0:
        print(f"\n✅ 优化方案有效！延误减少了 {improvement:.2f}%")
    else:
        print(f"\n⚠️ 优化效果不明显")
    
    print("="*70)
    
    # 保存结果
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    result_file = f"d:\\项目一\\config\\manual_contrast_result_{timestamp}.txt"
    
    with open(result_file, 'w', encoding='utf-8') as f:
        f.write("合肥长江中路信号配时对比测试结果\n")
        f.write("="*60 + "\n\n")
        f.write(f"测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"仿真时长：{SIMULATION_TIME} 秒\n\n")
        
        f.write("配时方案:\n")
        f.write("-"*60 + "\n")
        f.write(f"官方配时：东直={OFFICIAL_GREEN[0]}s, 东左={OFFICIAL_GREEN[1]}s, "
                f"南直={OFFICIAL_GREEN[2]}s, 南左={OFFICIAL_GREEN[3]}s\n")
        f.write(f"优化配时：东直={OPTIMIZED_GREEN[0]}s, 东左={OPTIMIZED_GREEN[1]}s, "
                f"南直={OPTIMIZED_GREEN[2]}s, 南左={OPTIMIZED_GREEN[3]}s\n\n")
        
        f.write("测试结果:\n")
        f.write("-"*60 + "\n")
        f.write(f"官方配时平均延误：{official_delay:.2f} 秒/车\n")
        f.write(f"优化配时平均延误：{optimized_delay:.2f} 秒/车\n")
        f.write(f"延误降低率：{improvement:.2f}%\n")
    
    print(f"\n详细结果已保存到：{result_file}")
    print("="*70)
    
    subprocess.Popen(["notepad", result_file])

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断测试")
    except Exception as e:
        print(f"\n✗ 测试失败：{e}")
        import traceback
        traceback.print_exc()
