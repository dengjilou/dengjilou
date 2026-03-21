# -*- coding: utf-8 -*-
"""
完整对比测试 - 最可靠版本
使用 sumo 命令行 + 正确的 TraCI 初始化
"""

import traci
import subprocess
import time
from datetime import datetime

# ==================== 配置参数 ====================
PORT = 8813
NET_FILE = "d:\\项目一\\config\\changjiang.net.xml"
ROUTE_FILE = "d:\\项目一\\config\\routes_final_fixed.rou.xml"
SIMULATION_TIME = 3600


OFFICIAL_GREEN = [30, 20, 25, 15]
OPTIMIZED_GREEN = [31, 18, 30, 11]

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
    
    
    print(f"\n{'='*70}")
    print(f"开始测试：{scheme_name}")
    print(f"{'='*70}")
    print(f"绿灯时长：东直={green_times[0]}s, 东左={green_times[1]}s, "
          f"南直={green_times[2]}s, 南左={green_times[3]}s")
    
    sumo_process = None
    
    try:

        print("\n[准备] 清理旧进程...")
        for _ in range(3):
            subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True, capture_output=True)
            subprocess.run("taskkill /F /IM sumo-gui.exe 2>$null", shell=True, capture_output=True)
            time.sleep(0.5)
        
        # 启动 SUMO（使用 sumo 命令行，带 TraCI 服务器）
        print("[启动] 启动 SUMO 仿真...")
        cmd = [
            "sumo",
            "--net-file", NET_FILE,
            "--route-files", ROUTE_FILE,
            "--remote-port", str(PORT),
            "--begin", "0",
            "--end", str(SIMULATION_TIME),
            "--step-length", "1"
        ]
        
        print(f"[命令] {' '.join(cmd)}")
        sumo_process = subprocess.Popen(cmd)
        
        # 等待 SUMO 启动和连接
        print(f"[连接] 等待 SUMO 启动并连接 TraCI (最多 120 秒)...")
        connected = False
        start_wait = time.time()
        
        while time.time() - start_wait < 120:  # 最多等 120 秒
            try:
                traci.init(PORT)
                print(f"✓ 连接成功 (等待{time.time()-start_wait:.1f}秒)")
                connected = True
                break
            except:
                time.sleep(2)
                if int(time.time() - start_wait) % 10 == 0:
                    print(f"  已等待 {time.time()-start_wait:.0f} 秒...")
        
        if not connected:
            print("✗ 连接超时")
            return None
        

        print("[设置] 配置信号配时...")
        tls_list = traci.trafficlight.getIDList()
        if not tls_list:
            print("✗ 未找到交通灯")
            traci.close()
            if sumo_process:
                sumo_process.terminate()
            return None
        
        tls_id = tls_list[0]
        print(f"找到交通灯：{tls_id}")
        
        phases = build_phases(green_times)
        logic = traci.trafficlight.Logic(0, 0, len(phases), phases)
        traci.trafficlight.setProgramLogic(tls_id, logic)
        traci.trafficlight.setProgram(tls_id, 0)
        print(f"✓ 信号配时已设置 (周期={sum(green_times)+12}秒，{len(phases)}个相位)")
        

        print(f"\n[仿真] 开始 {SIMULATION_TIME} 秒仿真...")
        
        vehicle_waiting_times = {}
        total_waiting_seconds = 0
        
        step = 0
        while step < SIMULATION_TIME:
            traci.simulationStep()
            

            if step > 0 and step % 300 == 0:
                progress = step / SIMULATION_TIME * 100
                print(f"  进度：{step}/{SIMULATION_TIME} 秒 ({progress:.1f}%)")
            

            vehicles = traci.vehicle.getIDList()
            for veh_id in vehicles:
                speed = traci.vehicle.getSpeed(veh_id)
                if speed < 0.1:
                    total_waiting_seconds += 1
                    if veh_id not in vehicle_waiting_times:
                        vehicle_waiting_times[veh_id] = 0
                    vehicle_waiting_times[veh_id] += 1
            
            step += 1
        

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
    
    
    print("="*70)
    print("合肥长江中路信号配时对比测试 - 完整 3600 秒版")
    print("="*70)
    print(f"仿真时长：{SIMULATION_TIME} 秒 (1 小时)")
    print(f"测试时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    
    # 测试 1: 官方配时
    official_delay = run_full_simulation(OFFICIAL_GREEN, "官方配时方案")
    
    if official_delay is None:
        print("\n✗ 官方配时仿真失败，终止测试")
        return
    

    print("\n" + "="*70)
    print("等待 5 秒后开始下一轮测试...")
    print("="*70)
    time.sleep(5)
    
    # 测试 2: 优化配时
    optimized_delay = run_full_simulation(OPTIMIZED_GREEN, "优化配时方案")
    
    if optimized_delay is None:
        print("\n✗ 优化配时仿真失败")
        return
    

    if official_delay > 0:
        improvement = (official_delay - optimized_delay) / official_delay * 100
    else:
        improvement = 0
    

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
    

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    result_file = f"d:\\项目一\\config\\final_contrast_result_{timestamp}.txt"
    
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
