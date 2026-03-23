@echo off
echo ============================================
echo   企业微信应用 - Git 仓库初始化脚本
echo ============================================
echo.

:: 检查 git 是否安装
where git >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] Git 未安装！
    echo 请先安装 Git: https://git-scm.com/download/win
    echo.
    pause
    exit /b 1
)

echo [1/6] 初始化 Git 仓库...
git init

echo.
echo [2/6] 配置 .gitignore (忽略敏感文件)...
:: .gitignore 已存在

echo.
echo [3/6] 添加所有文件到暂存区...
git add .

echo.
echo [4/6] 创建初始提交...
git commit -m "feat: 初始化企业微信代开发应用项目结构

- 添加完整的项目目录结构
- 配置 GitHub Actions CI/CD 工作流
- 添加 GitHub Issue 和 PR 模板
- 创建 CONTRIBUTING.md 贡献指南
- 添加 MIT 开源许可证
- 配置文件模板和示例"

echo.
echo [5/6] 显示仓库状态...
git status

echo.
echo [6/6] 项目结构:
echo.
tree /F /A

echo.
echo ============================================
echo   Git 仓库初始化完成！
echo ============================================
echo.
echo 下一步:
echo 1. 在 GitHub/GitLab 创建远程仓库
echo 2. 添加远程仓库: git remote add origin <你的仓库地址>
echo 3. 推送代码: git push -u origin main
echo.
echo 团队成员克隆命令:
echo   git clone <仓库地址>
echo.
pause
