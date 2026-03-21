# -*- coding: utf-8 -*-
"""
创建 5 倍和 6 倍流量路由文件
"""

import re
from datetime import datetime

def multiply_flow(multiplier):
    """创建 multiplier 倍流量文件"""
    
    input_file = "d:\\项目一\\config\\routes_final.rou.xml"
    output_file = f"d:\\项目一\\config\\routes_{multiplier}x.rou.xml"
    
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 替换所有 vehsPerHour
    def replace_rate(match):
        old_rate = float(match.group(1))
        new_rate = int(old_rate * multiplier)
        return f'vehsPerHour="{new_rate}"'
    
    new_content = re.sub(r'vehsPerHour="([\d.]+)"', replace_rate, content)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(new_content)
    
    # 计算总流量
    rates = [float(m.group(1)) for m in re.finditer(r'vehsPerHour="([\d.]+)"', content)]
    total_old = sum(rates)
    total_new = sum(int(r * multiplier) for r in rates)
    
    print(f"\n{'='*70}")
    print(f"{multiplier}倍流量配置")
    print(f"{'='*70}")
    print(f"原始总流量：{total_old:.0f} pcu/h")
    print(f"{multiplier}倍总流量：{total_new:.0f} pcu/h")
    print(f"文件已保存：{output_file}")
    
    return total_new

print("="*70)
print("创建高流量路由文件")
print("="*70)
print(f"时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

# 创建 5 倍和 6 倍流量
flow_5x = multiply_flow(5)
flow_6x = multiply_flow(6)

print(f"\n【流量对比】")
print("-"*70)
print(f"原始流量：~6000 pcu/h")
print(f"3 倍流量：~18000 pcu/h (饱和度 39%)")
print(f"5 倍流量：~{flow_5x:.0f} pcu/h (预计饱和度 65%)")
print(f"6 倍流量：~{flow_6x:.0f} pcu/h (预计饱和度 78%)")
print("="*70)
print("\n✓ 流量文件已准备就绪！")
