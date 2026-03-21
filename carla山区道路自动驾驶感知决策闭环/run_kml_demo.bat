@echo off
chcp 65001 >nul
echo ================================================
echo   螺丝壳山路 KML 自动驾驶演示 - 快速启动
echo ================================================
echo.
echo [提示] 正在检查 conda 环境...
echo.

:: 检查 conda 是否可用
where conda >nul 2>nul
if %errorlevel% neq 0 (
    echo [错误] 未找到 conda 命令！
    echo 请先安装 Anaconda 或 Miniconda
    pause
    exit /b 1
)

:: 激活 conda 环境
echo [步骤 1/3] 激活 conda 环境：carla_0.9.13
call conda activate carla_0.9.13
if %errorlevel% neq 0 (
    echo [错误] conda 环境激活失败！
    echo 请确认已创建 carla_0.9.13 环境
    pause
    exit /b 1
)
echo [成功] conda 环境已激活
echo.

:: 切换到脚本目录
echo [步骤 2/3] 进入工作目录...
cd /d "%~dp0"
echo [成功] 当前目录：%CD%
echo.

:: 运行主脚本
echo [步骤 3/3] 启动 KML 自动驾驶演示...
echo [提示] 按 ESC 键可随时退出
echo.
python run_kml_demo.py

:: 显示退出信息
echo.
echo ================================================
echo   演示已结束
echo ================================================
echo.
pause
