import os

project = r"d:\项目一"


for folder in ["config", "src", "results"]:
    os.makedirs(os.path.join(project, folder), exist_ok=True)

# 创建 run_project.bat
bat = """@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist "D:\\DLR\\SUMO\\bin\\netconvert.exe" (
    echo [1/2] 生成路网...
    "D:\\DLR\\SUMO\\bin\\netconvert.exe" --configuration-file config\\changjiang.netccfg
    if %ERRORLEVEL% EQU 0 (
        echo.
        echo [2/2] 运行优化...
        python src\\ga_sumo_signal_optimization.py
        echo.
        echo 完成!
    )
) else (
    echo 未找到 SUMO
    pause
    exit /b 1
)
pause
"""
with open(os.path.join(project, "run_project.bat"), "w", encoding="gbk") as f:
    f.write(bat)

# 创建 requirements.txt
req = """traci==1.26.0
sumolib==1.26.0
numpy>=1.24.0
matplotlib>=3.7.0
pandas>=2.0.0
"""
with open(os.path.join(project, "requirements.txt"), "w", encoding="utf-8") as f:
    f.write(req)

# 创建 changjiang.nod.xml
nod = """<?xml version="1.0" encoding="UTF-8"?>
<nodes xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/nodes_file.xsd">
    <node id="J1" x="0" y="0" type="traffic_light"/>
    <node id="E_start" x="150" y="0" type="priority"/>
    <node id="W_start" x="-150" y="0" type="priority"/>
    <node id="N_start" x="0" y="150" type="priority"/>
    <node id="S_start" x="0" y="-150" type="priority"/>
</nodes>
"""
with open(os.path.join(project, "config", "changjiang.nod.xml"), "w", encoding="utf-8") as f:
    f.write(nod)

# 创建 changjiang.netccfg
netccfg = """<?xml version="1.0" encoding="UTF-8"?>
<configuration xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/netconvertConfiguration.xsd">
    <input>
        <node-files value="changjiang.nod.xml"/>
        <edge-files value="changjiang.edg.xml"/>
        <connection-files value="changjiang.con.xml"/>
        <tllogic-files value="changjiang.tll.xml"/>
    </input>
    <output>
        <output-file value="changjiang.net.xml"/>
    </output>
    <processing>
        <no-turnarounds value="true"/>
        <offset.disable-normalization value="true"/>
        <lefthand value="false"/>
        <ignore-errors value="true"/>
    </processing>
</configuration>
"""
with open(os.path.join(project, "config", "changjiang.netccfg"), "w", encoding="utf-8") as f:
    f.write(netccfg)

# 创建 changjiang.sumocfg
sumocfg = """<?xml version="1.0" encoding="UTF-8"?>
<configuration xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://sumo.dlr.de/xsd/sumoConfiguration.xsd">
    <input>
        <net-file value="changjiang.net.xml"/>
        <route-files value="changjiang.rou.xml"/>
        <additional-files value="changjiang.tll.xml"/>
    </input>
    <time>
        <begin value="0"/>
        <end value="3600"/>
        <step-length value="1"/>
    </time>
    <processing>
        <time-to-teleport value="-1"/>
        <waiting-time-memory value="100"/>
    </processing>
    <report>
        <no-warnings value="true"/>
        <no-step-log value="true"/>
    </report>
    <traci_server>
        <remote-port value="8813"/>
    </traci_server>
</configuration>
"""
with open(os.path.join(project, "config", "changjiang.sumocfg"), "w", encoding="utf-8") as f:
    f.write(sumocfg)

print("✓ 基础文件创建成功！")
print("下一步：运行 create_project.py 创建剩余文件")