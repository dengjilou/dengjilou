import traci
import random
import subprocess
import os
import time
from datetime import datetime

class SignalOptimizer:
    def __init__(self):
        self.phase_min = 10
        self.phase_max = 60
        self.population_size = 15
        self.generations = 30
        self.tls_id = "J1"
        self.num_phases = 4
        self.yellow_time = 3
        
    def evaluate_individual(self, individual, individual_index):
        
        sumo_proc = None
        try:
            # 启动 SUMO
            sumo_binary = r"D:\DLR\SUMO\bin\sumo-gui.exe"
            project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
            config_dir = os.path.join(project_root, 'config')
            sumocfg_path = os.path.join(config_dir, 'changjiang.sumocfg')
            
            sumo_cmd = [
                sumo_binary,
                "-c", sumocfg_path,
                "--remote-port", "8813",
                "--start"
            ]
            
            print(f"  [{individual_index}] 启动 SUMO...")
            sumo_proc = subprocess.Popen(sumo_cmd, cwd=config_dir, 
                                        stdout=subprocess.PIPE, 
                                        stderr=subprocess.PIPE, 
                                        encoding='utf-8')
            
            # 等待 SUMO 启动并连接
            print(f"  [{individual_index}] 等待 SUMO 启动...")
            connected = False
            for i in range(60):
                time.sleep(1)
                if sumo_proc.poll() is not None:
                    stdout, stderr = sumo_proc.communicate()
                    raise Exception(f"SUMO 启动失败：{stderr}")
                
                try:
                    traci.init(8813)
                    connected = True
                    print(f"  [{individual_index}] ✓ 连接成功")
                    break
                except:
                    if i == 59:
                        raise Exception("SUMO 启动超时")
            
            if not connected:
                raise Exception("无法连接到 TraCI")
            

            time.sleep(3)
            vehicles = traci.vehicle.getIDList()
            print(f"  [{individual_index}] 检测到 {len(vehicles)} 辆车")
            

            total_wait = 0
            vehicle_count = 0
            sim_step = 0
            max_steps = 3600
            phase_index = 0
            
            print(f"  [{individual_index}] 开始评估 (3600 秒)...")
            
            while sim_step < max_steps:
                green_duration = individual[phase_index]
                

                traci.trafficlight.setPhase(self.tls_id, phase_index * 2)
                
                for _ in range(green_duration):
                    if sim_step >= max_steps:
                        break
                    traci.simulationStep()
                    vehicles = traci.vehicle.getIDList()
                    for v in vehicles:
                        total_wait += traci.vehicle.getWaitingTime(v)
                        vehicle_count += 1
                    sim_step += 1
                
                # 黄灯
                traci.trafficlight.setPhase(self.tls_id, phase_index * 2 + 1)
                for _ in range(self.yellow_time):
                    if sim_step >= max_steps:
                        break
                    traci.simulationStep()
                    vehicles = traci.vehicle.getIDList()
                    for v in vehicles:
                        total_wait += traci.vehicle.getWaitingTime(v)
                        vehicle_count += 1
                    sim_step += 1
                
                phase_index = (phase_index + 1) % 4
                
                if len(vehicles) == 0 and sim_step > 100:
                    print(f"  [{individual_index}] 无车辆，提前结束")
                    break
            
            if vehicle_count == 0:
                return 999999
            
            avg_wait = total_wait / vehicle_count
            print(f"  [{individual_index}] ✓ 完成：平均等待={avg_wait:.2f}秒 (车辆数:{vehicle_count})")
            return avg_wait
            
        except Exception as e:
            print(f"  [{individual_index}] ✗ 错误：{e}")
            return 999999
        finally:
            # 关闭 SUMO
            try:
                traci.close()
            except:
                pass
            if sumo_proc:
                sumo_proc.terminate()
                sumo_proc.wait()
                print(f"  [{individual_index}] SUMO 已关闭")
    
    def create_individual(self):
        return [random.randint(self.phase_min, self.phase_max) for _ in range(self.num_phases)]
    
    def create_population(self):
        return [self.create_individual() for _ in range(self.population_size)]
    
    def select(self, population, fitnesses):
        tournament_size = 5
        selected = []
        for _ in range(len(population)):
            candidates = random.sample(list(zip(population, fitnesses)), tournament_size)
            winner = min(candidates, key=lambda x: x[1])[0]
            selected.append(winner[:])
        return selected
    
    def crossover(self, parent1, parent2):
        if random.random() < 0.8:
            point = random.randint(1, self.num_phases - 1)
            child1 = parent1[:point] + parent2[point:]
            child2 = parent2[:point] + parent1[point:]
            return child1, child2
        return parent1[:], parent2[:]
    
    def mutate(self, individual):
        for i in range(len(individual)):
            if random.random() < 0.1:
                individual[i] += random.randint(-5, 5)
                individual[i] = max(self.phase_min, min(self.phase_max, individual[i]))
        return individual
    
    def optimize(self):
        print("=" * 80)
        print("SUMO 交通信号优化 - 遗传算法 (最终版)")
        print("=" * 80)
        print(f"开始时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"种群大小：{self.population_size}")
        print(f"迭代代数：{self.generations}")
        print(f"绿灯范围：{self.phase_min}-{self.phase_max}秒")
        print("=" * 80)
        
        best_individual = None
        best_fitness = 999999
        
        for gen in range(self.generations):
            gen_start = time.time()
            print(f"\n{'='*60}")
            print(f"第 {gen + 1}/{self.generations} 代")
            print(f"{'='*60}")
            
            population = self.create_population()
            fitnesses = []
            
            for i, individual in enumerate(population):
                fit = self.evaluate_individual(individual, i + 1)
                fitnesses.append(fit)
            

            gen_best_idx = fitnesses.index(min(fitnesses))
            gen_best_individual = population[gen_best_idx]
            gen_best_fitness = fitnesses[gen_best_idx]
            
            if gen_best_fitness < best_fitness:
                best_individual = gen_best_individual
                best_fitness = gen_best_fitness
            
            gen_time = time.time() - gen_start
            remaining = (self.generations - gen - 1) * gen_time / 60
            
            print(f"\n【第{gen + 1}代结果】")
            print(f"  最优个体：{best_individual}")
            print(f"  平均等待：{best_fitness:.2f}秒")
            print(f"  本代耗时：{gen_time:.0f}秒")
            print(f"  预计剩余：{remaining:.1f}分钟")
        
        print("\n" + "=" * 80)
        print("🎉 优化完成！")
        print("=" * 80)
        print(f"最优绿灯时长：{best_individual}")
        print(f"  - 东西直行：{best_individual[0]}秒")
        print(f"  - 东西左转：{best_individual[1]}秒")
        print(f"  - 南北直行：{best_individual[2]}秒")
        print(f"  - 南北左转：{best_individual[3]}秒")
        print(f"平均等待时间：{best_fitness:.2f}秒")
        print("=" * 80)
        
        return best_individual, best_fitness

if __name__ == "__main__":
    optimizer = SignalOptimizer()
    optimizer.optimize()
