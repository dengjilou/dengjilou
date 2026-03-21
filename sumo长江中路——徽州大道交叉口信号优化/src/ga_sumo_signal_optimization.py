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
        self.cycle_time = 120  # 信号周期 120 秒
        self.yellow_time = 3  # 黄灯时长 3 秒
        self.sumo_process = None
        

        # tll.xml 中定义了 8 个相位（4 个绿灯相位 + 4 个黄灯相位）
        # 使用 tll.xml 中定义的相位状态，通过 setPhase 切换


        
    def _start_sumo(self):
        sumo_binary = r"D:\DLR\SUMO\bin\sumo-gui.exe"
        

        project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        config_dir = os.path.join(project_root, 'config')
        sumocfg_path = os.path.join(config_dir, 'changjiang.sumocfg')
        
        sumo_cmd = [
            sumo_binary,
            "-c", sumocfg_path,
            "--remote-port", "8813",
            "--verbose"
        ]
        
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 启动 SUMO（合肥长江中路 - 真实路网）...")
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 配置文件：{sumocfg_path}")
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 工作目录：{config_dir}")
        self.sumo_process = subprocess.Popen(sumo_cmd, cwd=config_dir, stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding='utf-8')
        print(f"[{datetime.now().strftime('%H:%M:%S')}] 等待 SUMO 启动（30 秒）...")
        

        for i in range(30):
            time.sleep(1)
            if self.sumo_process.poll() is not None:
                stdout, stderr = self.sumo_process.communicate()
                print(f"[错误] SUMO 启动失败！退出码：{self.sumo_process.returncode}")
                if stdout:
                    print(f"[标准输出] {stdout}")
                if stderr:
                    print(f"[错误信息] {stderr}")
                raise Exception("SUMO 启动失败")
        
        print(f"[{datetime.now().strftime('%H:%M:%S')}] SUMO 已启动，开始连接 TraCI...")
        
        # 尝试连接 TraCI，最多重试 10 次
        for attempt in range(10):
            try:
                time.sleep(2)
                traci.init(8813)
                print(f"[{datetime.now().strftime('%H:%M:%S')}] TraCI 连接成功！")
                

                print(f"[{datetime.now().strftime('%H:%M:%S')}] 准备开始仿真...")
                return
            except Exception as e:
                print(f"[重试 {attempt + 1}/10] 连接失败：{e}")
                if attempt == 9:
                    raise Exception("无法连接到 TraCI 服务器")
    
    def create_individual(self):
        return [random.randint(self.phase_min, self.phase_max) for _ in range(self.num_phases)]
    
    def create_population(self):
        return [self.create_individual() for _ in range(self.population_size)]
    
    def fitness(self, individual):
        """评估个体适应度 - 最小化平均等待时间
            
        参数:
            individual: [东西直行绿灯，东西左转绿灯，南北直行绿灯，南北左转绿灯]
        """
        try:


            total_wait = 0
            vehicle_count = 0
            sim_step = 0
            max_steps = 3600  # 仿真跑满 3600 秒（1 小时）
            

            phase_index = 0
            vehicles = traci.vehicle.getIDList()
            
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
                    break
            
            if vehicle_count == 0:
                return 999999
            
            avg_wait = total_wait / vehicle_count
            return avg_wait
                    
        except Exception as e:
            print(f"[Fitness 错误] {type(e).__name__}: {e}")
            return 999999
    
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
        print("SUMO 交通信号优化 - 遗传算法")
        print("=" * 80)
        print(f"开始时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"种群大小：{self.population_size}")
        print(f"迭代代数：{self.generations}")
        print(f"绿灯范围：{self.phase_min}-{self.phase_max}秒")
        print("=" * 80)
        print("开始优化...")
        print()
        
        # 启动 SUMO
        self._start_sumo()
        
        try:
            print("[成功] 已连接到 TraCI 服务器")
            print()
            

            print("[自动] 开始仿真...")
            traci.simulationStep(0)
            print("[成功] 仿真已启动！")
            print()
            

            print("[等待] 等待车辆生成...")
            for i in range(10):
                time.sleep(1)
                vehicles = traci.vehicle.getIDList()
                if len(vehicles) > 0:
                    print(f"[成功] 检测到 {len(vehicles)} 辆车！")
                    break
            else:
                print("[警告] 未检测到车辆，继续执行...")
            
            population = self.create_population()
            
            for gen in range(self.generations):
                gen_start = time.time()
                print(f"第 {gen + 1}/{self.generations} 代...")
                
                fitnesses = []
                for i, individual in enumerate(population):
                    fit = self.fitness(individual)
                    fitnesses.append(fit)
                    print(f"  个体 {i + 1}/{len(population)}: 绿灯时长={individual}, 平均等待={fit:.2f}秒")
                
                best_idx = fitnesses.index(min(fitnesses))
                best_individual = population[best_idx]
                best_fitness = fitnesses[best_idx]
                
                gen_time = time.time() - gen_start
                remaining = (self.generations - gen - 1) * gen_time / 60
                
                print(f"  【结果】最优：{best_individual}, 平均等待：{best_fitness:.2f}秒")
                print(f"  【进度】耗时：{gen_time:.0f}秒，剩余：{remaining:.1f}分钟")
                print()
                
                if gen < self.generations - 1:
                    new_population = []
                    new_population.append(best_individual[:])
                    
                    while len(new_population) < self.population_size:
                        parent1, parent2 = random.sample(population, 2)
                        child1, child2 = self.crossover(parent1, parent2)
                        new_population.append(self.mutate(child1))
                        if len(new_population) < self.population_size:
                            new_population.append(self.mutate(child2))
                    
                    population = new_population
            
            print("=" * 80)
            print("优化完成！")
            print("=" * 80)
            print(f"最优解：绿灯时长={best_individual}")
            print(f"平均等待：{best_fitness:.2f}秒")
            print(f"总耗时：{(time.time() - gen_start * self.generations) / 60:.1f}分钟")
            print("=" * 80)
            
            return best_individual, best_fitness
        finally:
            # 关闭 SUMO
            try:
                traci.close()
            except:
                pass
            if self.sumo_process:
                self.sumo_process.terminate()

if __name__ == "__main__":
    optimizer = SignalOptimizer()
    optimizer.optimize()