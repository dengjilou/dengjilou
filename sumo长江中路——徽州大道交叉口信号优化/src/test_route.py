#!/usr/bin/env python
# -*- coding: utf-8 -*-

import os
import sys
import subprocess
import time

config_dir = r"d:\项目一\config"
sumo_bin = r"D:\DLR\SUMO\bin\sumo.exe"
sumocfg = os.path.join(config_dir, "changjiang.sumocfg")

print("=" * 60)
print("SUMO 路由测试")
print("=" * 60)
print(f"配置文件：{sumocfg}")
print()


with open(sumocfg, 'r', encoding='utf-8') as f:
    content = f.read()
    print("配置内容:")
    print(content)
    print()

# 运行 SUMO 仿真 100 秒
cmd = [
    sumo_bin,
    "-c", sumocfg,
    "--end", "100",
    "--no-step-log",
    "--duration-log.disable",
]

print(f"运行命令：{' '.join(cmd)}")
print()
print("开始仿真...")
print("-" * 60)

result = subprocess.run(cmd, capture_output=True, text=True)

print("STDOUT:")
print(result.stdout)
print()
print("STDERR:")
print(result.stderr)
print()
print("=" * 60)
print(f"返回码：{result.returncode}")
print("=" * 60)
