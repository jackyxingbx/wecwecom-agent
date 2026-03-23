@echo off
echo ============================================
echo   代码检查与格式化脚本
echo ============================================
echo.

:: 检查 Python 是否安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] Python 未安装！
    pause
    exit /b 1
)

echo [1/3] 安装代码检查工具...
pip install flake8 black --quiet

echo.
echo [2/3] 运行 Black 代码格式化检查...
black --check --diff .

echo.
echo [3/3] 运行 Flake8 代码检查...
flake8 . --count --show-source --statistics

echo.
echo ============================================
echo   检查完成！
echo ============================================
pause
