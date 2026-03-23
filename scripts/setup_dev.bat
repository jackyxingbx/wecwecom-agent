@echo off
echo ============================================
echo   开发环境设置脚本
echo ============================================
echo.

:: 检查 Python 是否安装
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] Python 未安装！
    echo 请从 https://www.python.org/downloads/ 安装 Python 3.10+
    pause
    exit /b 1
)

echo [1/5] 创建虚拟环境...
python -m venv venv

echo.
echo [2/5] 激活虚拟环境...
call venv\Scripts\activate

echo.
echo [3/5] 升级 pip...
python -m pip install --upgrade pip

echo.
echo [4/5] 安装依赖...
pip install -r requirements.txt

echo.
echo [5/5] 配置项目...
if not exist "config\config.yaml" (
    copy config\config.example.yaml config\config.yaml
    echo 已创建 config\config.yaml，请编辑该文件配置企业微信参数
)

echo.
echo ============================================
echo   开发环境设置完成！
echo ============================================
echo.
echo 启动开发服务器:
echo   venv\Scripts\activate
echo   python app.py
echo.
pause
