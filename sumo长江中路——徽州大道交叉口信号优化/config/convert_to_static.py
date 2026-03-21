# -*- coding: utf-8 -*-
"""
将 actuated 交通灯改为 static，并设置固定配时
"""

import re

def modify_traffic_lights(input_file, output_file, green_times):
    """
    input_file: 输入路网文件
    output_file: 输出路网文件
    green_times: 各相位绿灯时间列表 [东直，东左，南直，南左]
    """
    
    with open(input_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 修改 type="actuated" 为 type="static"
    content = content.replace('type="actuated"', 'type="static"')
    
    # 移除所有 minDur 和 maxDur 属性
    content = re.sub(r'\s+minDur="[\d.]+"', '', content)
    content = re.sub(r'\s+maxDur="[\d.]+"', '', content)
    
    # 修改 J1 的相位时间 (J1 是主要路口)
    # 原始有 48 个相位，每 4 个相位为一组（绿灯 + 黄灯），共 12 组
    # 我们需要根据给定的绿灯时间重新分配
    
    east_straight = green_times[0]  # 东进口直行
    east_left = green_times[1]      # 东进口左转
    south_straight = green_times[2] # 南进口直行
    south_left = green_times[3]     # 南进口左转
    
    # 周期时间
    cycle_time = east_straight + 3 + east_left + 3 + south_straight + 3 + south_left + 3
    
    print(f"信号配时方案:")
    print(f"  东进口直行：{east_straight}s")
    print(f"  东进口左转：{east_left}s")
    print(f"  南进口直行：{south_straight}s")
    print(f"  南进口左转：{south_left}s")
    print(f"  周期总长：{cycle_time}s")
    
    # 由于 J1 的相位非常复杂，我们采用简单策略：
    # 将所有相位的 duration 统一设置为对应的绿灯时间
    # 这样每个相位都会按照固定配时运行
    
    lines = content.split('\n')
    new_lines = []
    
    in_j1_logic = False
    phase_counter = 0
    
    for line in lines:
        if '<tlLogic id="J1"' in line:
            in_j1_logic = True
            phase_counter = 0
        
        if in_j1_logic and '</tlLogic>' in line:
            in_j1_logic = False
            phase_counter = 0
        
        if in_j1_logic and '<phase ' in line:
            # 判断相位类型
            if 'GGGGGG' in line and 'state="GGGGGG' in line[:100]:
                # 东进口直行相位
                duration = east_straight
            elif 'yyyyyy' in line and 'state="yyyyyy' in line[:100]:
                # 黄灯，保持 3 秒
                duration = 3
            elif 'GGrrrr' in line or 'Ggrrrr' in line:
                # 东进口左转相位
                duration = east_left
            elif 'yyrrrr' in line:
                # 左转黄灯
                duration = 3
            elif 'GGGGGg' in line or 'GGGGGG' in line:
                # 其他方向相位
                # 简化处理：按顺序分配
                mod_phase = phase_counter % 8
                if mod_phase == 0:
                    duration = east_straight
                elif mod_phase == 2:
                    duration = east_left
                elif mod_phase == 4:
                    duration = south_straight
                elif mod_phase == 6:
                    duration = south_left
                else:
                    duration = 3  # 黄灯
            else:
                # 默认保持原时间或 30 秒
                match = re.search(r'duration="(\d+)"', line)
                if match:
                    duration = int(match.group(1))
                else:
                    duration = 30
            
            # 替换 duration 值
            line = re.sub(r'duration="\d+"', f'duration="{duration}"', line)
            phase_counter += 1
        
        new_lines.append(line)
    
    content = '\n'.join(new_lines)
    
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"✓ 已修改路网文件：{output_file}")

if __name__ == "__main__":
    # 官方配时
    print("="*70)
    print("官方配时方案")
    print("="*70)
    modify_traffic_lights(
        "d:\\项目一\\config\\changjiang.net.xml",
        "d:\\项目一\\config\\changjiang_official.net.xml",
        [30, 20, 25, 15]  # 官方配时
    )
    
    print("\n" + "="*70)
    print("优化配时方案")
    print("="*70)
    modify_traffic_lights(
        "d:\\项目一\\config\\changjiang.net.xml",
        "d:\\项目一\\config\\changjiang_optimized.net.xml",
        [31, 18, 30, 11]  # 优化配时
    )
    
    print("\n✓ 所有路网文件已准备就绪！")
