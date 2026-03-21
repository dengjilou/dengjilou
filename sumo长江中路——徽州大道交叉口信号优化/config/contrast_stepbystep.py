# -*- coding: utf-8 -*-
"""
完整对比测试 - 分步启动版本
先启动 SUMO，等待其就绪后再连接
"""

import traci
import subprocess
import time
from datetime import datetime
import os

# ==================== 配置参数 ====================
PORT = 8813
NET_FILE = "d:\\项目一\\config\\changjiang.net.xml"
ROUTE_FILE = "d:\\项目一\\config\\routes_final_fixed.rou.xml"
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

def run_full_simulation(green_times, scheme_name):
    """运行完整的 3600 秒仿真"""
    
    print(f"\n{'='*70}")
    print(f"开始测试：{scheme_name}")
    print(f"{'='*70}")
    print(f"绿灯时长：东直={green_times[0]}s, 东左={green_times[1]}s, "
          f"南直={green_times[2]}s, 南左={green_times[3]}s")
    
    sumo_process = None
    
    try:
        # 清理旧进程
        print("\n[步骤 1/5] 清理旧进程...")
        subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True)
        subprocess.run("taskkill /F /IM sumo-gui.exe 2>$null", shell=True)
        time.sleep(2)
        
        # 启动 SUMO（带 TraCI 服务器，使用 GUI 模式）
        print("[步骤 2/5] 启动 SUMO 仿真 (带 TraCI 服务器)...")
        cmd = [
            "sumo-gui",
            "--net-file", NET_FILE,
            "--route-files", ROUTE_FILE,
            "--remote-port", str(PORT),
            "--begin", "0",
            "--end", str(SIMULATION_TIME),
            "--step-length", "1",
            "--start"  # 自动开始
        ]
        
        print(f"[命令] {' '.join(cmd)}")
        sumo_process = subprocess.Popen(cmd, creationflags=subprocess.CREATE_NEW_CONSOLE)
        
        # 等待 SUMO 启动
        print("[步骤 3/5] 等待 SUMO 启动 (10 秒)...")
        for i in range(10, 0, -1):
            print(f"  {i}...", end=" ", flush=True)
            time.sleep(1)
        print("完成")
        
        # 连接 TraCI
        print("[步骤 4/5] 连接 TraCI 服务器...")
        max_attempts = 30
        for attempt in range(1, max_attempts + 1):
            try:
                traci.init(PORT)
                print(f"✓ 连接成功 (尝试{attempt}次)")
                break
            except Exception as e:
                if attempt < max_attempts:
                    print(f"  重试中... ({attempt}/{max_attempts})")
                    time.sleep(2)
                else:
                    print("✗ 连接失败")
                    raise TimeoutError("无法连接到 SUMO")
        
        # 设置信号配时
        print("[步骤 5/5] 设置信号配时...")
        tls_list = traci.trafficlight.getIDList()
        if not tls_list:
            print("✗ 未找到交通灯")
            traci.close()
            sumo_process.terminate()
            return None
        
        tls_id = tls_list[0]
        
        # 获取当前相位信息
        current_phase = traci.trafficlight.getPhase(tls_id)
        print(f"当前交通灯 ID: {tls_id}")
        print(f"当前相位索引：{current_phase}")
        
        # 设置新的配时方案 (使用 program)
        phases = build_phases(green_times)
        
        # 创建新的配时程序
        logic = traci.trafficlight.Logic(0, 0, len(phases), phases)
        traci.trafficlight.setProgramLogic(tls_id, logic)
        traci.trafficlight.setProgram(tls_id, 0)  # 设置为活动程序
        
        print(f"✓ 信号配时已设置 (周期={sum(green_times)+12}秒，{len(phases)}个相位)")
        
        # 运行仿真并统计数据
        print(f"\n[仿真] 开始 {SIMULATION_TIME} 秒仿真...")
        
        vehicle_waiting_times = {}  # 每辆车的等待时间
        total_waiting_seconds = 0  # 累计等待时间
        
        step = 0
        while step < SIMULATION_TIME:
            traci.simulationStep()
            
            # 进度显示（每 300 秒显示一次）
            if step > 0 and step % 300 == 0:
                progress = step / SIMULATION_TIME * 100
                print(f"  进度：{step}/{SIMULATION_TIME} 秒 ({progress:.1f}%)")
            
            # 获取所有车辆
            vehicles = traci.vehicle.getIDList()
            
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
        
        # 计算平均延误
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
        
        # 清理
        traci.close()
        sumo_process.terminate()
        try:
            sumo_process.wait(timeout=10)
        except:
            subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True)
        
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
        
        subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True)
        return None

def main():
    """主函数"""
    
    print("="*70)
    print("合肥长江中路信号配时对比测试 - 分步启动版")
    print("="*70)
    print(f"仿真时长：{SIMULATION_TIME} 秒 (1 小时)")
    print(f"测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # 测试 1: 官方配时
    official_delay = run_full_simulation(OFFICIAL_GREEN, "官方配时方案")
    
    if official_delay is None:
        print("\n✗ 官方配时仿真失败，终止测试")
        return
    
    # 等待一下
    print("\n" + "="*70)
    print("等待 5 秒后开始下一轮测试...")
    print("="*70)
    time.sleep(5)
    
    # 测试 2: 优化配时
    optimized_delay = run_full_simulation(OPTIMIZED_GREEN, "优化配时方案")
    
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
        f.write(f"延误降低率：{improvement:.2f}%\n")
    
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
