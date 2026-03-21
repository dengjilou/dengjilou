# -*- coding: utf-8 -*-
"""
完整对比测试：官方配时 vs 优化配时 - 可靠版本
直接嵌入所有配置，不依赖 sumocfg 文件
"""

import traci
import subprocess
import time
from datetime import datetime

# ==================== 配置参数 ====================
PORT = 8813
NET_FILE = "d:\\项目一\\config\\changjiang.net.xml"
ROUTE_FILE = "d:\\项目一\\config\\routes_final_fixed.rou.xml"
SIMULATION_TIME = 3600  # 完整仿真 1 小时

# 两种配时方案
OFFICIAL_GREEN = [30, 20, 25, 15]  # 官方配时
OPTIMIZED_GREEN = [31, 18, 30, 11]  # 优化配时

def build_phases(green_durations):
    """构建相位序列"""
    phases = []
    
    # 相位 1: 东西直行
    phases.append(["GGGrrrGGGrrrGGGrrr", int(green_durations[0])])
    phases.append(["yyyyyyyryyyyyyyry", 3])
    
    # 相位 2: 东西左转
    phases.append(["lllLLLlllLLLlllLLL", int(green_durations[1])])
    phases.append(["yyyrrryyyyyyyyyyyy", 3])
    
    # 相位 3: 南北直行
    phases.append(["rrrGGGrrrGGGrrrGGG", int(green_durations[2])])
    phases.append(["rrryyyrrryyyrrryyy", 3])
    
    # 相位 4: 南北左转
    phases.append(["LLLrrrLLLrrrLLLrrr", int(green_durations[3])])
    phases.append(["yyyrrryyyrrryyyrrr", 3])
    
    return phases

def run_simulation_with_sumo(green_times, scheme_name):
    """运行完整的 3600 秒仿真"""
    
    print(f"\n{'='*70}")
    print(f"开始测试：{scheme_name}")
    print(f"{'='*70}")
    print(f"绿灯时长：东直={green_times[0]}s, 东左={green_times[1]}s, "
          f"南直={green_times[2]}s, 南左={green_times[3]}s")
    
    sumo_process = None
    
    try:
        # 清理旧进程
        print("\n[准备] 清理旧进程...")
        for _ in range(3):
            subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True, capture_output=True)
            subprocess.run("taskkill /F /IM sumo-gui.exe 2>$null", shell=True, capture_output=True)
            time.sleep(0.5)
        
        # 启动 SUMO (使用 remote-port 参数)
        print("[启动] 启动 SUMO 仿真 (带 TraCI 服务器)...")
        cmd = [
            "sumo",
            "--net-file", NET_FILE,
            "--route-files", ROUTE_FILE,
            "--remote-port", str(PORT),
            "--begin", "0",
            "--end", str(SIMULATION_TIME),
            "--step-length", "1"
        ]
        
        print(f"命令：{' '.join(cmd)}")
        sumo_process = subprocess.Popen(cmd)
        
        # 等待连接（最多 60 秒）
        print(f"[连接] 等待 TraCI 连接 (最多 60 秒)...")
        connected = False
        for attempt in range(60):
            try:
                traci.init(PORT, timeout=5)
                print(f"✓ 连接成功 (尝试{attempt+1}秒)")
                connected = True
                break
            except Exception as e:
                if attempt < 59:
                    if attempt % 10 == 0:
                        print(f"  重试中... ({attempt+1}/60)")
                    time.sleep(1)
        
        if not connected:
            print("✗ 连接超时")
            return None
        
        # 设置信号配时
        tls_list = traci.trafficlight.getIDList()
        if not tls_list:
            print("✗ 未找到交通灯")
            traci.close()
            if sumo_process:
                sumo_process.terminate()
            return None
        
        tls_id = tls_list[0]
        phases = build_phases(green_times)
        traci.trafficlight.setRedYellowPhaseDefinition(tls_id, phases)
        print(f"✓ 信号配时已设置 (周期={sum(green_times)+12}秒)")
        
        # 运行仿真并统计数据
        print(f"[仿真] 开始 {SIMULATION_TIME} 秒仿真...")
        print(f"  进度：0%", end="", flush=True)
        
        vehicle_waiting_times = {}  # 每辆车的等待时间
        total_vehicle_seconds = 0  # 累计车辆存在时间
        total_waiting_seconds = 0  # 累计等待时间
        
        step = 0
        while step < SIMULATION_TIME:
            traci.simulationStep()
            
            # 进度显示（每 300 秒显示一次）
            if step > 0 and step % 300 == 0:
                print(f"\r  进度：{step}/{SIMULATION_TIME} 秒 ({step/SIMULATION_TIME*100:.1f}%)", end="", flush=True)
            
            # 获取所有车辆
            vehicles = traci.vehicle.getIDList()
            total_vehicle_seconds += len(vehicles)
            
            for veh_id in vehicles:
                # 获取车辆速度
                speed = traci.vehicle.getSpeed(veh_id)
                
                # 如果速度低于 0.1 m/s，认为车辆在等待
                if speed < 0.1:
                    total_waiting_seconds += 1
                    
                    # 记录每辆车的等待时间
                    if veh_id not in vehicle_waiting_times:
                        vehicle_waiting_times[veh_id] = 0
                    vehicle_waiting_times[veh_id] += 1
            
            step += 1
        
        print(f"\r  进度：{SIMULATION_TIME}/{SIMULATION_TIME} 秒 (100.0%)")
        
        # 计算平均延误
        if vehicle_waiting_times:
            total_vehicles = len(vehicle_waiting_times)
            avg_delay = total_waiting_seconds / total_vehicles
        else:
            total_vehicles = 0
            avg_delay = 0
        
        print(f"\n✓ 仿真完成")
        print(f"  总车辆数：{total_vehicles}")
        print(f"  总车·秒数：{total_vehicle_seconds}")
        print(f"  总等待时间：{total_waiting_seconds} 秒")
        print(f"  平均延误：{avg_delay:.2f} 秒/车")
        
        # 清理
        traci.close()
        if sumo_process:
            sumo_process.terminate()
            try:
                sumo_process.wait(timeout=10)
            except:
                subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True, capture_output=True)
        
        return avg_delay
        
    except Exception as e:
        print(f"✗ 仿真失败：{e}")
        import traceback
        traceback.print_exc()
        
        if sumo_process:
            sumo_process.terminate()
        
        try:
            traci.close()
        except:
            pass
        
        subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True, capture_output=True)
        return None

def main():
    """主函数"""
    
    print("="*70)
    print("合肥长江中路信号配时对比测试 - 完整版")
    print("="*70)
    print(f"仿真时长：{SIMULATION_TIME} 秒 (1 小时)")
    print(f"测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # 测试 1: 官方配时
    official_delay = run_simulation_with_sumo(OFFICIAL_GREEN, "官方配时方案")
    
    if official_delay is None:
        print("\n✗ 官方配时仿真失败，终止测试")
        return
    
    # 等待一下
    print("\n" + "="*70)
    print("等待 5 秒后开始下一轮测试...")
    print("="*70)
    time.sleep(5)
    
    # 测试 2: 优化配时
    optimized_delay = run_simulation_with_sumo(OPTIMIZED_GREEN, "优化配时方案")
    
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
    print("🎉 对比测试完成！")
    print("="*70)
    print("\n【最终测试结果】")
    print(f"  官方配时平均延误：{official_delay:.2f} 秒/车")
    print(f"  优化配时平均延误：{optimized_delay:.2f} 秒/车")
    print(f"  延误降低率：{improvement:.2f}%")
    
    if improvement > 0:
        print(f"\n✅ 优化方案有效！延误减少了 {improvement:.2f}%")
    else:
        print(f"\n⚠️ 优化效果不明显，可能需要进一步调整")
    
    print("="*70)
    
    # 保存结果
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    result_file = f"d:\\项目一\\config\\contrast_result_{timestamp}.txt"
    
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
        f.write(f"延误降低率：{improvement:.2f}%\n\n")
        
        f.write("说明:\n")
        f.write("-"*60 + "\n")
        f.write("平均延误 = 所有车辆等待时间总和 / 车辆总数\n")
        f.write("等待定义：车速 < 0.1 m/s\n")
    
    print(f"\n详细结果已保存到：{result_file}")
    print("="*70)
    
    # 打开结果文件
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
    finally:
        subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True)
        subprocess.run("taskkill /F /IM sumo-gui.exe 2>$null", shell=True)
