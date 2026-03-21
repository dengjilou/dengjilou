
# 直接修改 routes_final.rou.xml 的流量并运行对比

import subprocess
import time
from datetime import datetime
import xml.etree.ElementTree as ET
import re
import os

SIM_TIME = 3600

def modify_flow(multiplier):
    """修改 flow 文件"""
    with open("d:\\项目一\\config\\routes_final.rou.xml", 'r', encoding='utf-8') as f:
        content = f.read()
    
    def replace_rate(m):
        old = float(m.group(1))
        return f'vehsPerHour="{int(old * multiplier)}"'
    
    new_content = re.sub(r'vehsPerHour="([\d.]+)"', replace_rate, content)
    
    out_file = f"d:\\项目一\\config\\routes_test_{multiplier}x.rou.xml"
    with open(out_file, 'w', encoding='utf-8') as f:
        f.write(new_content)
    

    rates = [float(m.group(1)) for m in re.finditer(r'vehsPerHour="([\d.]+)"', content)]
    total = sum(int(r * multiplier) for r in rates)
    print(f"✓ 已创建 {multiplier}倍流量文件：{out_file}")
    print(f"  总流量：{total} pcu/h")
    return out_file

def run_test(name, routes):
    
    print(f"\n{'='*60}")
    print(f"开始：{name}")
    print(f"{'='*60}")
    
    trip_file = f"d:\\项目一\\config\\trip_{name}.xml"
    
    # 清理
    subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True)
    time.sleep(2)
    
    try:
        if os.path.exists(trip_file):
            os.remove(trip_file)
    except:
        pass
    
    # 运行
    print(f"[运行] {SIM_TIME}秒仿真...")
    ret = subprocess.run([
        "sumo",
        "--net-file", "d:\\项目一\\config\\changjiang.net.xml",
        "--route-files", routes,
        "--begin", "0",
        "--end", str(SIM_TIME),
        "--tripinfo-output", trip_file,
        "--no-step-log"
    ], timeout=600)
    
    if ret.returncode != 0:
        print("✗ 失败")
        return None
    
    # 统计
    print("[统计] 读取数据...")
    tree = ET.parse(trip_file)
    root = tree.getroot()
    
    total_wait = 0
    count = 0
    for t in root.findall('tripinfo'):
        total_wait += float(t.get('waitingTime', '0'))
        count += 1
    
    avg = total_wait / count if count > 0 else 0
    print(f"  车辆数：{count}")
    print(f"  平均延误：{avg:.2f}秒/车")
    
    return avg


print("="*60)
print("高流量对比测试")
print("="*60)

# 创建 3 倍流量
routes_3x = modify_flow(3)

time.sleep(1)


delay1 = run_test("official", routes_3x)

if delay1 is not None:
    print("\n等待 5 秒...")
    time.sleep(5)
    

    delay2 = run_test("optimized", routes_3x)
    
    if delay2 is not None:
        impr = (delay1 - delay2) / delay1 * 100 if delay1 > 0 else 0
        
        print("\n" + "="*60)
        print("结果")
        print("="*60)
        print(f"官方配时：{delay1:.2f}秒/车")
        print(f"优化配时：{delay2:.2f}秒/车")
        print(f"改进率：{impr:.2f}%")
        
        # 保存
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        with open(f"d:\\项目一\\结果_{ts}.txt", 'w', encoding='utf-8') as f:
            f.write(f"官方配时：{delay1:.2f}秒/车\n")
            f.write(f"优化配时：{delay2:.2f}秒/车\n")
            f.write(f"改进率：{impr:.2f}%\n")
        print(f"\n已保存到：结果_{ts}.txt")

subprocess.run("taskkill /F /IM sumo.exe 2>$null", shell=True)
