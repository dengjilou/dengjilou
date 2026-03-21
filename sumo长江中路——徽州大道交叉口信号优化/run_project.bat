@echo off
chcp 65001 >nul
echo ================================================
echo   合肥市长江中路信号优化项目 - 自动化运行系统
echo ================================================
echo.

:: 清理端口
echo [1/3] 清理占用端口...
taskkill /F /IM sumo-gui.exe 2>nul
taskkill /F /IM python.exe 2>nul
timeout /t 2 /nobreak >nul

:: 创建 results 文件夹
echo [2/3] 准备输出目录...
if not exist "results" mkdir results

:: 启动优化
echo [3/3] 启动遗传算法优化...
echo.
python src\ga_sumo_signal_optimization_final_complete.py

:: 显示结果
echo.
echo ================================================
echo   优化完成！
echo ================================================
echo.
echo 查看结果：
echo   - 最优绿灯时长：results\README.md
echo   - 详细数据：results\optimization_results.csv
echo   - 收敛曲线：results\convergence_curve.png
echo   - 运行日志：results\success.log
echo   - 错误日志：results\error.log (如果有)
echo.
pause
