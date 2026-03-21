@echo off
chcp 65001 >nul
echo ========================================
echo 项目二全自动运行脚本
echo ========================================

REM 检查conda环境
call conda env list | findstr "carla_0.9.13" >nul
if %errorlevel% neq 0 (
    echo 错误：找不到 conda 环境 carla_0.9.13
    pause
    exit /b 1
)

REM 激活conda环境
echo 正在激活 conda 环境...
call conda activate carla_0.9.13 || (
    echo 无法激活conda环境，请检查安装！
    pause
    exit /b 1
)

REM 进入工作目录
cd /d D:\CARLA_Latest\PythonAPI\examples

REM 检查必要文件
echo 正在检查必要文件...
if not exist guizhou-260312.osm.pbf (
    echo 错误：找不到 guizhou-260312.osm.pbf
    pause
    exit /b 1
)

if not exist final_path.csv (
    echo 错误：找不到 final_path.csv
    pause
    exit /b 1
)

REM 检查并安装依赖
echo 正在检查依赖...
pip list | findstr "opencv-python" >nul
if %errorlevel% neq 0 (
    echo 正在安装 opencv-python...
    pip install opencv-python
)

pip list | findstr "numpy" >nul
if %errorlevel% neq 0 (
    echo 正在安装 numpy...
    pip install numpy
)

pip list | findstr "matplotlib" >nul
if %errorlevel% neq 0 (
    echo 正在安装 matplotlib...
    pip install matplotlib
)

pip list | findstr "osmium" >nul
if %errorlevel% neq 0 (
    echo 正在安装 osmium...
    pip install osmium
)

REM 运行环境验证
echo 正在验证环境...
python check_env.py
if %errorlevel% neq 0 (
    echo 环境验证失败，请检查日志！
    pause
    exit /b 1
)

REM 地图处理与仿真录制
echo 正在运行主仿真脚本...
python run_final.py

REM 检查视频文件是否生成
echo 正在检查生成的视频文件...
if exist screw_shell_sunny.mp4 (
    echo ✅ 晴天视频生成成功: screw_shell_sunny.mp4
) else (
    echo ❌ 晴天视频生成失败
)

if exist screw_shell_foggy.mp4 (
    echo ✅ 雾天视频生成成功: screw_shell_foggy.mp4
) else (
    echo ❌ 雾天视频生成失败
)

REM 检查报告是否生成
if exist FINAL_REPORT.txt (
    echo ✅ 最终报告生成成功: FINAL_REPORT.txt
) else (
    echo ❌ 最终报告生成失败
)

echo.
echo ========================================
echo 所有任务完成！请查看生成的视频文件和FINAL_REPORT.txt
echo ========================================
pause