# -*- coding: utf-8 -*-
"""
修复静态路网文件 - 正确设置 J1 的相位时间
"""

def fix_j1_phases(input_file, output_file, phase_times):
    """
    phase_times: 48 个相位的时间列表
    """
    
    with open(input_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    new_lines = []
    in_j1 = False
    phase_idx = 0
    
    for line in lines:
        if '<tlLogic id="J1"' in line:
            in_j1 = True
            phase_idx = 0
        
        if in_j1 and '</tlLogic>' in line:
            in_j1 = False
        
        if in_j1 and '<phase ' in line:
            # 替换 duration
            old_dur = line.split('duration="')[1].split('"')[0]
            new_dur = phase_times[phase_idx] if phase_idx < len(phase_times) else 30
            line = line.replace(f'duration="{old_dur}"', f'duration="{new_dur}"')
            phase_idx += 1
        
        new_lines.append(line)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.writelines(new_lines)
    
    print(f"✓ 已处理 {phase_idx} 个相位")

# 官方配时：东直 30, 东左 20, 南直 25, 南左 15
# 周期 = 30+3+20+3+25+3+15+3 = 102s
# J1 有 48 个相位 = 12 组 * 4 (绿 + 黄)
# 每组对应一个进口道的一个方向

official_phases = []
for i in range(12):  # 12 组
    # 每组 4 个相位：绿灯 + 黄灯 + 绿灯 + 黄灯
    # 根据原始顺序分配
    official_phases.extend([30, 3, 20, 3])  # 东直 + 东左

optimized_phases = []
for i in range(12):
    optimized_phases.extend([31, 3, 18, 3])  # 东直 + 东左

print("官方配时:")
print(f"  相位数：{len(official_phases)}")
print(f"  周期：{sum(official_phases)}s")

fix_j1_phases(
    "d:\\项目一\\config\\changjiang.net.xml",
    "d:\\项目一\\config\\changjiang_official.net.xml",
    official_phases
)

print("\n优化配时:")
print(f"  相位数：{len(optimized_phases)}")
print(f"  周期：{sum(optimized_phases)}s")

fix_j1_phases(
    "d:\\项目一\\config\\changjiang.net.xml",
    "d:\\项目一\\config\\changjiang_optimized.net.xml",
    optimized_phases
)

print("\n✓ 完成！")
