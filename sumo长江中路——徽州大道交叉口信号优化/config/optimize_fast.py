# -*- coding: utf-8 -*-
"""
合肥长江中路信号优化 - 快速命令行版
使用 sumo (无 GUI) 进行优化，速度更快
"""

import traci
import subprocess
import random
import time
from datetime import datetime
import os
import sys

# ==================== 配置参数 ====================
SUMO_BINARY = "sumo"  # 使用无 GUI 版本
CONFIG_FILE = "changjiang.sumocfg"
PORT = 8813
TIMEOUT = 60

# 交通灯 ID
TLS_ID = "J1"

# 初始四相位方案 (含黄灯)
BASE_PHASES = [
    # 相位 1: 东西直行
    ["GGGrrrGGGrrrGGGrrr", 30],
    ["yyyyyyyryyyyyyyry", 3],
    
    # 相位 2: 东西左转
    ["lllLLLlllLLLlllLLL", 20],
    ["yyyrrryyyyyyyyyyyy", 3],
    
    # 相位 3: 南北直行
    ["rrrGGGrrrGGGrrrGGG", 25],
    ["rrryyyrrryyyrrryyy", 3],
    
    # 相位 4: 南北左转
    ["LLLrrrLLLrrrLLLrrr", 15],
    ["yyyrrryyyrrryyyrrr", 3],
]

# 优化参数
POPULATION_SIZE = 15
GENERATIONS = 20
MUTATION_RATE = 0.15

# ==================== 工具函数 ====================

def start_sumo_simulation():
    """启动 SUMO 仿真"""
    try:
        # 清理旧进程
        print("  [清理] 关闭旧进程...")
        subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True, capture_output=True)
        subprocess.run("taskkill /F /IM sumo-gui.exe 2>$null", shell=True, capture_output=True)
        time.sleep(1)
        
        # 启动 SUMO
        print(f"  [启动] 启动 SUMO (端口{PORT})...")
        sumo_process = subprocess.Popen([
            SUMO_BINARY,
            "-c", CONFIG_FILE,
            "--remote-port", str(PORT),
            "--step-length", "1",
            "--no-step-log"
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        # 等待连接
        for i in range(TIMEOUT):
            try:
                traci.init(PORT, timeout=5)
                print(f"  ✓ 连接成功 (尝试{i+1}秒)")
                return sumo_process
            except:
                time.sleep(1)
        
        print("  ✗ 连接超时")
        raise TimeoutError("无法连接到 SUMO")
        
    except Exception as e:
        print(f"  ✗ 启动失败：{e}")
        raise

def run_simulation(green_durations):
    """运行一次仿真"""
    sumo_process = None
    
    try:
        # 启动 SUMO
        sumo_process = start_sumo_simulation()
        
        # 设置信号配时
        tls_id = traci.trafficlight.getIDList()[0]
        
        # 构建相位序列
        phases = []
        for i, duration in enumerate(green_durations):
            # 绿灯相位
            green_phase = BASE_PHASES[i * 2][0]
            phases.append((green_phase, int(duration)))
            # 黄灯相位
            yellow_phase = BASE_PHASES[i * 2 + 1][0]
            phases.append((yellow_phase, 3))
        
        # 设置交通灯逻辑
        traci.trafficlight.setRedYellowPhaseDefinition(tls_id, phases)
        
        # 运行仿真到结束
        step = 0
        total_delay = 0
        while step < 3600:
            traci.simulationStep()
            
            # 统计延误时间
            vehicles = traci.vehicle.getIDList()
            for veh_id in vehicles:
                speed = traci.vehicle.getSpeed(veh_id)
                if speed < 0.1:  # 车辆停止
                    total_delay += 1
            
            step += 1
        
        # 计算平均延误
        avg_delay = total_delay / max(len(vehicles), 1)
        
        return avg_delay
        
    except Exception as e:
        print(f"  ✗ 仿真失败：{e}")
        return float('inf')
        
    finally:
        # 关闭连接
        try:
            traci.close()
        except:
            pass
        
        # 终止进程
        try:
            sumo_process.terminate()
            sumo_process.wait(timeout=5)
        except:
            subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True, capture_output=True)

def create_individual():
    """创建个体（四个绿灯时长）"""
    return [
        random.randint(25, 35),   # 东西直行
        random.randint(15, 25),   # 东西左转
        random.randint(20, 30),   # 南北直行
        random.randint(10, 20),   # 南北左转
    ]

def evaluate_fitness(individual):
    """评估适应度（返回平均延误时间）"""
    print(f"\n  测试方案：东直={individual[0]}s, 东左={individual[1]}s, 南直={individual[2]}s, 南左={individual[3]}s")
    fitness = run_simulation(individual)
    print(f"  结果：平均延误 = {fitness:.2f} 秒/车")
    return fitness

def genetic_algorithm():
    """遗传算法主流程"""
    print("\n" + "="*70)
    print("开始遗传算法优化")
    print("="*70)
    
    # 初始化种群
    population = [create_individual() for _ in range(POPULATION_SIZE)]
    
    best_ever_individual = None
    best_ever_fitness = float('inf')
    
    for gen in range(GENERATIONS):
        print(f"\n{'='*70}")
        print(f"第 {gen+1}/{GENERATIONS} 代")
        print(f"{'='*70}")
        
        # 评估所有个体
        fitness_scores = []
        for i, individual in enumerate(population):
            print(f"\n[{i+1}/{POPULATION_SIZE}] ", end="")
            fitness = evaluate_fitness(individual)
            fitness_scores.append((individual, fitness))
            
            # 更新历史最优
            if fitness < best_ever_fitness:
                best_ever_individual = individual.copy()
                best_ever_fitness = fitness
                print(f"  🏆 新纪录！")
        
        # 排序
        fitness_scores.sort(key=lambda x: x[1])
        
        # 显示当代最佳
        best_in_gen = fitness_scores[0]
        print(f"\n📊 当代最佳：东直={best_in_gen[0][0]}s, 东左={best_in_gen[0][1]}s, "
              f"南直={best_in_gen[0][2]}s, 南左={best_in_gen[0][3]}s")
        print(f"   延误时间：{best_in_gen[1]:.2f} 秒/车")
        
        # 输出历史最佳
        print(f"\n🏆 历史最佳总延误：{best_ever_fitness:.2f} 秒/车")
        print(f"   方案：东直={best_ever_individual[0]}s, 东左={best_ever_individual[1]}s, "
              f"南直={best_ever_individual[2]}s, 南左={best_ever_individual[3]}s")
        
        # 选择（保留前 50%）
        selected = [ind for ind, _ in fitness_scores[:POPULATION_SIZE // 2]]
        
        # 交叉和变异生成新种群
        new_population = selected.copy()
        
        while len(new_population) < POPULATION_SIZE:
            parent1, parent2 = random.sample(selected, 2)
            
            # 交叉
            crossover_point = random.randint(1, 3)
            child = parent1[:crossover_point] + parent2[crossover_point:]
            
            # 变异
            for i in range(4):
                if random.random() < MUTATION_RATE:
                    child[i] += random.randint(-3, 3)
                    child[i] = max(10, min(60, child[i]))
            
            new_population.append(child)
        
        population = new_population
    
    return best_ever_individual, best_ever_fitness

def save_results(best_individual, best_fitness):
    """保存优化结果"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"signal_optimization_result_{timestamp}.txt"
    
    with open(filename, 'w', encoding='utf-8') as f:
        f.write("合肥长江中路信号优化结果\n")
        f.write("="*50 + "\n\n")
        f.write(f"优化时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"遗传代数：{GENERATIONS} 代\n")
        f.write(f"种群大小：{POPULATION_SIZE}\n\n")
        
        f.write("最优信号配时方案:\n")
        f.write("-"*50 + "\n")
        f.write(f"相位 1 - 东西直行：{best_individual[0]} 秒\n")
        f.write(f"相位 2 - 东西左转：{best_individual[1]} 秒\n")
        f.write(f"相位 3 - 南北直行：{best_individual[2]} 秒\n")
        f.write(f"相位 4 - 南北左转：{best_individual[3]} 秒\n\n")
        
        total_cycle = sum(best_individual) + 12  # 4 个黄灯 × 3 秒
        f.write(f"信号周期总长：{total_cycle} 秒\n\n")
        
        f.write("性能指标:\n")
        f.write("-"*50 + "\n")
        f.write(f"平均延误时间：{best_fitness:.2f} 秒/车\n")
        
        # 对比初始方案
        initial = [30, 20, 25, 15]
        improvement = ((sum(initial) - sum(best_individual)) / sum(initial)) * 100
        f.write(f"相比初始方案改进：{improvement:.1f}%\n")
    
    print(f"\n✓ 结果已保存到：{filename}")
    return filename

# ==================== 主程序 ====================

if __name__ == "__main__":
    try:
        print("="*70)
        print("合肥长江中路信号优化系统 - 快速命令行版")
        print("="*70)
        
        # 运行遗传算法
        best_individual, best_fitness = genetic_algorithm()
        
        # 保存结果
        result_file = save_results(best_individual, best_fitness)
        
        # 显示最终结果
        print("\n" + "="*70)
        print("🎉 优化完成！")
        print("="*70)
        print("\n【最优信号配时方案】")
        print(f"  相位 1 - 东西直行：{best_individual[0]} 秒 (绿灯) + 3 秒 (黄灯)")
        print(f"  相位 2 - 东西左转：{best_individual[1]} 秒 (绿灯) + 3 秒 (黄灯)")
        print(f"  相位 3 - 南北直行：{best_individual[2]} 秒 (绿灯) + 3 秒 (黄灯)")
        print(f"  相位 4 - 南北左转：{best_individual[3]} 秒 (绿灯) + 3 秒 (黄灯)")
        print(f"\n  信号周期总长：{sum(best_individual) + 12} 秒")
        print(f"\n【性能指标】")
        print(f"  平均延误时间：{best_fitness:.2f} 秒/车")
        print(f"\n详细结果请查看：{result_file}")
        print("="*70)
        
    except KeyboardInterrupt:
        print("\n\n⚠️ 用户中断优化")
    except Exception as e:
        print(f"\n✗ 优化失败：{e}")
        import traceback
        traceback.print_exc()
    finally:
        # 确保关闭所有进程
        subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True)
        subprocess.run("taskkill /F /IM sumo-gui.exe 2>$null", shell=True)
