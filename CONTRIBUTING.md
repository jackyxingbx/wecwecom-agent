# 贡献指南

感谢您对项目感兴趣！我们欢迎各种形式的贡献，包括但不限于代码提交、问题反馈、文档改进等。

## 目录

- [行为准则](#行为准则)
- [快速开始](#快速开始)
- [开发环境设置](#开发环境设置)
- [开发流程](#开发流程)
- [代码规范](#代码规范)
- [提交规范](#提交规范)
- [Pull Request 流程](#pull-request-流程)
- [问题反馈](#问题反馈)

## 行为准则

参与本项目的所有成员都应遵守以下行为准则：

- 保持友好和包容的态度
- 尊重不同的观点和经验
- 建设性地批评，优雅地接受批评
- 关注对团队最有利的事情
- 展现对社区其他成员的同情心

## 快速开始

1. Fork 本仓库
2. 克隆你的 Fork：`git clone https://github.com/YOUR_USERNAME/wecom-agent.git`
3. 添加上游仓库：`git remote add upstream https://github.com/original-owner/wecom-agent.git`
4. 创建特性分支：`git checkout -b feature/your-feature-name`

## 开发环境设置

### 前置要求

- Python 3.10+
- MySQL 5.7+ 或 8.0+
- Git

### 安装步骤

1. **克隆并进入项目目录**

```bash
git clone https://github.com/YOUR_USERNAME/wecom-agent.git
cd wecom-agent
```

2. **创建虚拟环境**

```bash
# 使用 venv
python -m venv venv

# 激活虚拟环境
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate
```

3. **安装依赖**

```bash
pip install -r requirements.txt
```

4. **配置环境**

```bash
# 复制配置模板
cp config/config.example.yaml config/config.yaml
cp .env.example .env

# 编辑 config/config.yaml 填写你的配置
# 编辑 .env 填写环境变量
```

5. **初始化数据库**

```bash
python scripts/init_db.py
```

6. **启动开发服务器**

```bash
python app.py
```

## 开发流程

### 1. 创建特性分支

```bash
# 确保与上游同步
git fetch upstream
git checkout main
git merge upstream/main

# 创建新分支
git checkout -b feature/your-feature-name
# 或
git checkout -b fix/your-bug-fix-name
```

### 2. 进行开发

- 在新分支上编写代码
- 编写或更新相应的测试
- 保持代码清洁，遵循代码规范

### 3. 提交代码

```bash
git add .
git commit -m "feat: add new feature"
```

### 4. 保持分支同步

```bash
# 定期从 main 分支拉取更新
git fetch upstream
git rebase upstream/main
```

### 5. 推送并创建 PR

```bash
git push origin feature/your-feature-name
```

## 代码规范

### Python 代码规范

- 遵循 [PEP 8](https://www.python.org/dev/peps/pep-0008/) 风格指南
- 使用 4 个空格缩进
- 行长度限制在 100 个字符以内
- 所有公共模块、函数、类应包含 docstring

### 命名规范

- 模块名：使用小写下划线命名（如 `contact_sync.py`）
- 类名：使用 PascalCase 命名（如 `ContactSyncService`）
- 函数名：使用小写下划线命名（如 `sync_contacts`）
- 常量：使用全大写下划线命名（如 `MAX_RETRY_COUNT`）

### 文档规范

- 所有公共 API 应包含 docstring
- 复杂逻辑应添加行内注释
- 更新相应的 README 和文档

### 导入规范

```python
# 标准库
import os
import sys
from datetime import datetime

# 第三方库
import flask
import yaml

# 本地导入
from models.contact import Contact
from services.wecom_client import WeComClient
```

## 提交规范

### 提交信息格式

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Type 类型

- `feat`: 新功能
- `fix`: 修复 bug
- `docs`: 文档更新
- `style`: 代码格式（不影响功能）
- `refactor`: 重构（不是新功能或修复）
- `perf`: 性能优化
- `test`: 测试相关
- `chore`: 构建或辅助工具的变动

### 示例

```
feat(contacts): 添加通讯录增量同步功能

- 支持按时间范围同步
- 添加同步状态缓存
- 优化大批量数据同步性能

Closes #123
```

## Pull Request 流程

### 1. 创建 PR

- 使用清晰的标题和描述
- 关联相关的问题（使用 `Closes #123` 或 `Refs #456`）
- 列出所有变更内容

### 2. PR 模板

```markdown
## 描述
请简要描述这个 PR 的变更内容。

## 变更类型
- [ ] 新功能 (feat)
- [ ] 修复bug (fix)
- [ ] 文档更新 (docs)
- [ ] 代码重构 (refactor)
- [ ] 其他 (chore)

## 测试
- [ ] 我已添加测试
- [ ] 不需要测试（请说明原因）

## 截图（如果适用）

## 检查清单
- [ ] 我的代码遵循代码规范
- [ ] 我已经自测过
- [ ] 我已经更新了相关文档
```

### 3. Code Review

- 积极响应代码审查意见
- 对每个意见进行回复或修改
- 保持 PR 专注于一个功能

## 问题反馈

### Bug 报告

请包含以下信息：

- 问题描述
- 复现步骤
- 预期行为
- 实际行为
- 环境信息（操作系统、Python 版本等）
- 相关日志或截图

### 功能请求

请包含以下信息：

- 功能描述
- 使用场景
- 可能的实现方案
- 任何相关的参考资料

## 许可证

通过贡献代码，您同意将您的贡献按照项目的 MIT 许可证发布。
