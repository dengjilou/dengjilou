# 固定配时对比 - 直接命令行版本

import subprocess
import time
from datetime import datetime
import xml.etree.ElementTree as ET

print("="*70)
print("固定配时对比测试")
print("="*70)

routes = "d:\\项目一\\config\\routes_3x.rou.xml"
net_official = "d:\\项目一\\config\\changjiang_official.net.xml"
net_optimized = "d:\\项目一\\config\\changjiang_optimized.net.xml"

def run_test(name, net):
    trip = f"d:\\项目一\\config\\trip_{name}_static.xml"
    
    print(f"\n{name}:")
    print("-" * 50)
    
    # 运行
    subprocess.run([
        "sumo",
        "--net-file", net,
        "--route-files", routes,
        "--begin", "0",
        "--end", "3600",
        "--tripinfo-output", trip,
        "--no-step-log"
    ])
    
    # 统计
    try:
        tree = ET.parse(trip)
        nodes = tree.findall('tripinfo')
        count = len(nodes)
        total_wait = sum(float(n.get('waitingTime','0')) for n in nodes)
        avg = total_wait / count if count > 0 else 0
        
        print(f"  车辆数：{count}")
        print(f"  总等待：{total_wait:.2f}秒")
        print(f"  平均延误：{avg:.2f}秒/车")
        
        return avg, count
    except:
        print("  ✗ 读取失败")
        return None, None

# 官方
delay1, count1 = run_test("official", net_official)

if delay1 is not None:
    print("\n等待 5 秒...")
    time.sleep(5)
    
    # 优化
    delay2, count2 = run_test("optimized", net_optimized)
    
    if delay2 is not None:
        impr = (delay1 - delay2) / delay1 * 100 if delay1 > 0 else 0
        
        print("\n" + "="*70)
        print("结果")
        print("="*70)
        print(f"官方：{delay1:.2f}秒/车 ({count1}辆)")
        print(f"优化：{delay2:.2f}秒/车 ({count2}辆)")
        print(f"改进：{impr:.2f}%")
        
        # 保存
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        with open(f"d:\\项目一\\static_result_{ts}.txt", 'w', encoding='utf-8') as f:
            f.write(f"官方配时：{delay1:.2f}秒/车\n")
            f.write(f"优化配时：{delay2:.2f}秒/车\n")
            f.write(f"改进率：{impr:.2f}%\n")
        print(f"\n已保存：static_result_{ts}.txt")
