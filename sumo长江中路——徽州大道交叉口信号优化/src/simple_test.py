

import traci
import subprocess
import time
import os

sumo_binary = r"D:\DLR\SUMO\bin\sumo-gui.exe"
config_dir = r"d:\项目一\config"
sumocfg_path = os.path.join(config_dir, 'changjiang.sumocfg')

sumo_cmd = [
    sumo_binary,
    "-c", sumocfg_path,
    "--remote-port", "8813",
    "--start",
    "--step-length", "1"
]

print("="*60)
print("最简测试 - 仿真步进启动车辆")
print("="*60)
print("\n[步骤 1] 启动 SUMO GUI...")
sumo_proc = subprocess.Popen(sumo_cmd, cwd=config_dir)

print("[步骤 2] 等待连接...")
time.sleep(5)

try:
    traci.init(8813)
    print("✓ 连接成功！\n")
    

    print("[步骤 3] 手动仿真 100 步（每秒一步）...")
    for step in range(100):
        traci.simulationStep()
        vehicles = traci.vehicle.getIDList()
        
        if step < 10 or step % 10 == 0 or len(vehicles) > 0:
            print(f"  仿真时间 {step}s: 车辆数 = {len(vehicles)}")
            
        if len(vehicles) > 0:
            print(f"  ✓ 发现车辆！ID: {vehicles[:5]}...")  # 只显示前 5 辆
            break
    
    print(f"\n[步骤 4] 最终结果：检测到 {len(vehicles)} 辆车\n")
    
    if len(vehicles) > 0:
        print("✅ 成功！车辆可以正常生成！")
        print("\n[步骤 5] 继续监测 60 秒...")
        for i in range(60):
            traci.simulationStep()
            all_vehicles = traci.vehicle.getIDList()
            if len(all_vehicles) > 0:
                speeds = [traci.vehicle.getSpeed(v) for v in all_vehicles]
                avg_speed = sum(speeds) / len(all_vehicles)
                waiting_times = [traci.vehicle.getWaitingTime(v) for v in all_vehicles]
                total_waiting = sum(waiting_times)
                avg_waiting = total_waiting / len(all_vehicles)
                
                print(f"  {i+1}s: 车辆={len(all_vehicles)}, 平均速度={avg_speed:.2f}m/s, 平均等待={avg_waiting:.2f}s")
            else:
                print(f"  {i+1}s: 车辆=0")
            time.sleep(0.1)
    else:
        print("❌ 失败！即使使用仿真步进，车辆也无法生成！")
        print("\n这说明路由文件有严重问题！")
    
    print("\n" + "="*60)
    print("测试完成！")
    print("="*60)
    
except Exception as e:
    print(f"\n❌ 错误：{e}")
    import traceback
    traceback.print_exc()
finally:
    try:
        traci.close()
    except:
        pass
    sumo_proc.terminate()
