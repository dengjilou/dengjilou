# -*- coding: utf-8 -*-
"""
合肥长江中路信号优化 - 嵌入式配置版
直接在代码中配置所有参数，不依赖 sumocfg 文件
"""

import traci
import subprocess
import random
import time
from datetime import datetime

# ==================== 配置参数 ====================
PORT = 8813
SUMO_PATH = "sumo"

# 路网和路由文件
NET_FILE = "d:\\项目一\\config\\changjiang.net.xml"
ROUTE_FILE = "d:\\项目一\\config\\routes_final_fixed.rou.xml"

# 交通灯 ID
TLS_ID = "J1"

# 初始相位 (绿灯时长)
INITIAL_GREEN = [30, 20, 25, 15]  # [东西直行，东西左转，南北直行，南北左转]

# 遗传算法参数
POP_SIZE = 10
GENERATIONS = 15
MUTATION_RATE = 0.2

def run_ga_optimization():
    """运行遗传算法优化"""
    
    print("\n" + "="*70)
    print("合肥长江中路信号优化 - 嵌入式配置版")
    print("="*70)
    
    # 初始化种群
    population = []
    for _ in range(POP_SIZE):
        individual = [
            random.randint(25, 35),  # 东西直行
            random.randint(15, 25),  # 东西左转
            random.randint(20, 30),  # 南北直行
            random.randint(10, 20),  # 南北左转
        ]
        population.append(individual)
    
    best_solution = None
    best_fitness = float('inf')
    
    # 进化循环
    for gen in range(GENERATIONS):
        print(f"\n{'='*70}")
        print(f"第 {gen+1}/{GENERATIONS} 代")
        print(f"{'='*70}")
        
        # 评估每个个体
        fitnesses = []
        for i, individual in enumerate(population):
            print(f"\n[{i+1}/{POP_SIZE}] 测试：东直={individual[0]}s, 东左={individual[1]}s, "
                  f"南直={individual[2]}s, 南左={individual[3]}s")
            
            fitness = evaluate_individual(individual)
            fitnesses.append(fitness)
            
            if fitness < best_fitness:
                best_fitness = fitness
                best_solution = individual.copy()
                print(f"  🏆 新纪录！延误={fitness:.2f}")
        
        # 选择最优的一半
        combined = list(zip(population, fitnesses))
        combined.sort(key=lambda x: x[1])
        selected = [ind for ind, _ in combined[:POP_SIZE//2]]
        
        # 显示当代最佳
        print(f"\n📊 当代最佳：延误={combined[0][1]:.2f}")
        print(f"   方案：东直={combined[0][0][0]}s, 东左={combined[0][0][1]}s, "
              f"南直={combined[0][0][2]}s, 南左={combined[0][0][3]}s")
        
        # 生成新一代
        new_pop = selected.copy()
        while len(new_pop) < POP_SIZE:
            p1, p2 = random.sample(selected, 2)
            child = crossover(p1, p2)
            mutate(child)
            new_pop.append(child)
        
        population = new_pop
    
    return best_solution, best_fitness

def evaluate_individual(individual):
    """评估个体的适应度"""
    
    try:
        # 清理进程
        subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True, capture_output=True)
        time.sleep(0.5)
        
        # 启动 SUMO
        cmd = [
            SUMO_PATH,
            "--net-file", NET_FILE,
            "--route-files", ROUTE_FILE,
            "--remote-port", str(PORT),
            "--step-length", "1",
            "--begin", "0",
            "--end", "600",  # 只仿真 10 分钟加快速度
            "--no-step-log",
            "--quiet"
        ]
        
        sumo_proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        # 等待连接
        for attempt in range(20):
            try:
                traci.init(PORT, timeout=2)
                break
            except:
                time.sleep(1)
        else:
            print("  ✗ 连接失败")
            return float('inf')
        
        # 设置信号配时
        tls_list = traci.trafficlight.getIDList()
        if not tls_list:
            print("  ✗ 未找到交通灯")
            traci.close()
            sumo_proc.terminate()
            return float('inf')
        
        tls_id = tls_list[0]
        
        # 构建相位
        phases = build_phases(individual)
        traci.trafficlight.setRedYellowPhaseDefinition(tls_id, phases)
        
        # 运行仿真
        total_delay = 0
        vehicle_count = 0
        
        step = 0
        while step < 600:
            traci.simulationStep()
            
            # 统计
            vehicles = traci.vehicle.getIDList()
            vehicle_count += len(vehicles)
            
            for veh in vehicles:
                speed = traci.vehicle.getSpeed(veh)
                if speed < 0.1:
                    total_delay += 1
            
            step += 1
        
        # 计算平均延误
        avg_delay = total_delay / max(vehicle_count, 1)
        
        print(f"  ✓ 完成：延误={avg_delay:.2f}秒/车 (车辆数={vehicle_count})")
        
        # 清理
        traci.close()
        sumo_proc.terminate()
        sumo_proc.wait(timeout=5)
        
        return avg_delay
        
    except Exception as e:
        print(f"  ✗ 错误：{e}")
        return float('inf')
        
    finally:
        subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True, capture_output=True)

def build_phases(green_durations):
    """构建相位序列"""
    phases = [
        # 相位 1: 东西直行
        ["GGGrrrGGGrrrGGGrrr", int(green_durations[0])],
        ["yyyyyyyryyyyyyyry", 3],
        
        # 相位 2: 东西左转
        ["lllLLLlllLLLlllLLL", int(green_durations[1])],
        ["yyyrrryyyyyyyyyyyy", 3],
        
        # 相位 3: 南北直行
        ["rrrGGGrrrGGGrrrGGG", int(green_durations[2])],
        ["rrryyyrrryyyrrryyy", 3],
        
        # 相位 4: 南北左转
        ["LLLrrrLLLrrrLLLrrr", int(green_durations[3])],
        ["yyyrrryyyrrryyyrrr", 3],
    ]
    return phases

def crossover(p1, p2):
    """交叉操作"""
    point = random.randint(1, 3)
    return p1[:point] + p2[point:]

def mutate(individual):
    """变异操作"""
    for i in range(4):
        if random.random() < MUTATION_RATE:
            individual[i] += random.randint(-3, 3)
            individual[i] = max(10, min(60, individual[i]))

def save_result(solution, fitness):
    """保存结果"""
    filename = f"optimization_result_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    
    with open(filename, 'w', encoding='utf-8') as f:
        f.write("合肥长江中路信号优化结果\n")
        f.write("="*60 + "\n\n")
        f.write(f"优化时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"遗传代数：{GENERATIONS}\n")
        f.write(f"种群大小：{POP_SIZE}\n\n")
        
        f.write("最优信号配时方案:\n")
        f.write("-"*60 + "\n")
        f.write(f"相位 1 - 东西直行：{solution[0]} 秒 (绿灯) + 3 秒 (黄灯)\n")
        f.write(f"相位 2 - 东西左转：{solution[1]} 秒 (绿灯) + 3 秒 (黄灯)\n")
        f.write(f"相位 3 - 南北直行：{solution[2]} 秒 (绿灯) + 3 秒 (黄灯)\n")
        f.write(f"相位 4 - 南北左转：{solution[3]} 秒 (绿灯) + 3 秒 (黄灯)\n\n")
        
        cycle_time = sum(solution) + 12
        f.write(f"信号周期总长：{cycle_time} 秒\n\n")
        
        f.write("性能指标:\n")
        f.write("-"*60 + "\n")
        f.write(f"平均延误时间：{fitness:.2f} 秒/车\n")
        
        # 改进率
        initial_total = sum(INITIAL_GREEN)
        optimized_total = sum(solution)
        improvement = abs(initial_total - optimized_total) / initial_total * 100
        f.write(f"相比初始方案改进：{improvement:.1f}%\n")
    
    return filename

# ==================== 主程序 ====================

if __name__ == "__main__":
    try:
        best_sol, best_fit = run_ga_optimization()
        
        if best_sol:
            print("\n" + "="*70)
            print("🎉 优化完成！")
            print("="*70)
            print("\n【最优方案】")
            print(f"  东西直行：{best_sol[0]} 秒")
            print(f"  东西左转：{best_sol[1]} 秒")
            print(f"  南北直行：{best_sol[2]} 秒")
            print(f"  南北左转：{best_sol[3]} 秒")
            print(f"\n  平均延误：{best_fit:.2f} 秒/车")
            
            result_file = save_result(best_sol, best_fit)
            print(f"\n详细结果已保存到：{result_file}")
            print("="*70)
            
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断")
    except Exception as e:
        print(f"\n✗ 优化失败：{e}")
        import traceback
        traceback.print_exc()
    finally:
        subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True)
