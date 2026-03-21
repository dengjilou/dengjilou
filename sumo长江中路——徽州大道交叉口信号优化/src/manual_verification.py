

import traci
import subprocess
import time
import os

# 启动 SUMO GUI
sumo_binary = r"D:\DLR\SUMO\bin\sumo-gui.exe"
config_dir = r"d:\项目一\config"
sumocfg_path = os.path.join(config_dir, 'changjiang.sumocfg')

sumo_cmd = [
    sumo_binary,
    "-c", sumocfg_path,
    "--remote-port", "8813",
    "--start"
]

print("="*60)
print("手动验证 - 交通仿真真实性检查")
print("="*60)
print("\n[步骤 1] 启动 SUMO GUI...")
sumo_proc = subprocess.Popen(sumo_cmd, cwd=config_dir)

print("[步骤 2] 等待连接...")
time.sleep(5)

try:
    traci.init(8813)
    print("✓ 连接成功！\n")
    

    print("[步骤 2.5] 检查路由定义...")
    try:
        routes = traci.vehicle.getRouteIDList()
        print(f"已加载的路由 ID: {routes}")
        

        vtypes = traci.vehicle.getTypeIDList()
        print(f"已加载的车型 ID: {vtypes}\n")
    except Exception as e:
        print(f"⚠ 无法获取路由信息：{e}\n")
    

    print("[步骤 3] 等待车辆生成（30 秒）...")
    for i in range(30):
        vehicles = traci.vehicle.getIDList()
        if i % 5 == 0 or len(vehicles) > 0:
            print(f"  {i+1}秒：当前车辆数 = {len(vehicles)}")
        time.sleep(1)
    
    print(f"\n[步骤 4] 检测到 {len(vehicles)} 辆车，开始详细监测...\n")
    

    test_vehicles = vehicles[:min(10, len(vehicles))]
    print(f"追踪车辆：{test_vehicles}\n")
    
    # 详细监测 60 秒
    print("[步骤 5] 详细监测 60 秒（每 5 秒记录一次）...\n")
    print(f"{'时间 (s)':<10} {'总车辆':<10} {'平均速度':<10} {'总等待':<10} {'平均等待':<10}")
    print("-"*60)
    
    for step in range(12):  # 60 秒 / 5 秒 = 12 次
        current_time = step * 5
        

        all_vehicles = traci.vehicle.getIDList()
        total_vehicles = len(all_vehicles)
        
        if total_vehicles > 0:
            speeds = [traci.vehicle.getSpeed(v) for v in all_vehicles]
            avg_speed = sum(speeds) / total_vehicles
            
            waiting_times = [traci.vehicle.getWaitingTime(v) for v in all_vehicles]
            total_waiting = sum(waiting_times)
            avg_waiting = total_waiting / total_vehicles
            

            print(f"{current_time:<10} {total_vehicles:<10} {avg_speed:<10.2f} {total_waiting:<10.2f} {avg_waiting:<10.2f}")
            

            if avg_waiting > 0:
                print(f"  → 发现等待车辆！")
                for v in all_vehicles[:5]:  # 只显示前 5 辆
                    wt = traci.vehicle.getWaitingTime(v)
                    speed = traci.vehicle.getSpeed(v)
                    pos = traci.vehicle.getPosition(v)
                    if wt > 0:
                        print(f"     车辆 {v}: 等待={wt:.1f}s, 速度={speed:.2f}m/s, 位置={pos}")
        else:
            print(f"{current_time:<10} {total_vehicles:<10} {'N/A':<10} {'N/A':<10} {'N/A':<10}")
        
        time.sleep(5)
    
    print("\n" + "="*60)
    print("[步骤 6] 检查路网和交通灯状态...")
    print("="*60)
    

    tls_id = "J1"
    try:
        phase = traci.trafficlight.getPhase(tls_id)
        program = traci.trafficlight.getCurrentProgramID(tls_id)
        print(f"交通灯 ID: {tls_id}")
        print(f"当前相位：{phase}")
        print(f"程序 ID: {program}")
        

        phases = traci.trafficlight.getAllProgramLogics(tls_id)[0].phases
        print(f"\n相位配置（共{len(phases)}个）:")
        for i, p in enumerate(phases):
            if hasattr(p, 'duration'):
                print(f"  相位{i}: 时长={p.duration}s, 状态={p.state}")
    except Exception as e:
        print(f"⚠ 无法获取交通灯信息：{e}")
    

    print("\n[步骤 7] 检查关键车道...")
    edges_to_check = ["E2W_0", "W2E_0", "N2S_0", "S2N_0"]
    for edge in edges_to_check:
        try:
            lane_count = traci.lane.getIDCount(edge)
            print(f"边 {edge}: {lane_count} 条车道")
        except:
            print(f"边 {edge}: 不存在或无法访问")
    
    print("\n" + "="*60)
    print("手动验证完成！")
    print("="*60)
    print("\n请观察 SUMO GUI 窗口：")
    print("1. 路口是否有车排队？")
    print("2. 车辆是正常行驶还是瞬间消失？")
    print("3. 根据上面的数据，等待时间是否大于 0？")
    print("\n按 Ctrl+C 关闭 SUMO...")
    

    while True:
        time.sleep(1)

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
