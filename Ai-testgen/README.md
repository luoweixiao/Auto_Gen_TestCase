# AI TestGen

> AI驱动的智能测试用例生成系统

[![Python Version](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Code Style](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

## 📋 目录

- [项目简介](#项目简介)
- [核心特性](#核心特性)
- [系统架构](#系统架构)
- [快速开始](#快速开始)
- [配置说明](#配置说明)
- [API文档](#api文档)
- [开发指南](#开发指南)
- [部署指南](#部署指南)
- [常见问题](#常见问题)

## 🎯 项目简介

AI TestGen 是一个基于人工智能的测试用例生成系统，能够自动从需求文档中提取关键信息，并生成高质量、可执行的测试用例。系统支持多种AI模型（通义千问、百度千帆、豆包大模型等），提供企业级的安全保障和成本控制。

### 支持的功能

- ✅ 智能需求分析
- ✅ 自动测试用例生成
- ✅ 多种生成策略（标准、优化）
- ✅ 测试用例质量验证
- ✅ 成本实时追踪
- ✅ 敏感信息脱敏
- ✅ 完整的审计日志
- ✅ 密钥安全管理
- ✅ Prometheus监控
- ✅ Docker容器化部署

## 🚀 核心特性

### 1. 智能生成引擎

- **多策略支持**: 标准生成、优化生成（多轮迭代）
- **业务域定制**: 支持Web应用、移动应用、API、数据库等不同业务域
- **质量保证**: 内置验证器确保生成用例质量

### 2. 企业级安全

- **数据脱敏**: 动态脱敏引擎，支持多种敏感信息类型
- **审计日志**: 完整的API调用审计，支持多种存储后端
- **密钥管理**: 安全的密钥存储和访问控制
- **安全中间件**: 认证、授权、速率限制、IP白名单

### 3. 成本控制

- **实时追踪**: 精确追踪每次API调用的Token使用和成本
- **预算控制**: 支持每日成本限制和告警
- **成本分析**: 详细的成本报告和趋势分析

### 4. 高可扩展性

- **适配器模式**: 支持多种AI模型，易于扩展新的模型
- **文档解析**: 支持XMind、Word、PDF等多种格式
- **插件化设计**: 支持自定义生成策略和验证规则

## 🏗️ 系统架构

```
ai-testgen/
├── config/              # 配置层
│   ├── settings.py      # 环境配置
│   ├── prompts.py       # Prompt模板库
│   └── security_rules.yaml  # 脱敏规则配置
├── models/              # 模型层（Pydantic）
│   ├── requirement.py   # 需求数据模型
│   ├── test_case.py     # 测试用例模型
│   └── api_response.py  # 统一响应模型
├── core/                # 核心引擎层
│   ├── generator.py     # 生成主流程（策略模式）
│   ├── validator.py     # 用例质量校验器
│   └── cost_tracker.py  # API成本实时追踪
├── adapters/            # 适配器层（开闭原则）
│   ├── base_adapter.py  # AI模型抽象基类
│   ├── qwen_adapter.py  # 通义千问实现
│   ├── qianfan_adapter.py  # 百度千帆实现
│   ├── doubao_adapter.py  # 豆包大模型实现
│   ├── glm_adapter.py  # 智谱GLM模型实现
│   ├── xmind_parser.py  # XMind解析器
│   └── document_parser.py  # Word/PDF解析器
├── security/            # 安全层
│   ├── sanitizer.py     # 动态脱敏引擎
│   ├── auditor.py       # 调用审计日志
│   └── vault.py         # 密钥安全管理
├── api/                 # 接口层
│   ├── main.py          # FastAPI主应用
│   ├── routes.py        # 路由定义
│   └── middleware.py    # 安全中间件
├── utils/               # 工具层
│   ├── logger.py        # 结构化日志
│   └── metrics.py       # Prometheus指标
├── tests/               # 测试用例
│   ├── conftest.py
│   ├── test_security.py
│   └── test_generator.py
└── scripts/             # 脚本工具
    ├── deploy.sh        # 一键部署脚本
    └── cost_report.py   # 月度成本分析
```

## 📦 快速开始

### 环境要求

- Python 3.9+
- pip 21.0+

### 安装步骤

1. **克隆项目**

```bash
git clone https://github.com/your-org/ai-testgen.git
cd ai-testgen
```

2. **创建虚拟环境**

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows
```

3. **安装依赖**

```bash
pip install -r requirements.txt
```

4. **配置环境变量**

```bash
cp .env.example .env
# 编辑 .env 文件，填入你的API密钥
```

5. **启动应用**

### 简化启动方法

使用我们提供的启动脚本，一键启动服务：

```bash
# Linux/Mac
bash start.sh

# Windows (PowerShell)
./start.ps1

# Windows (命令提示符)
start.ps1
```

启动脚本会自动：
- 检查并创建虚拟环境
- 安装依赖
- 创建并配置 .env 文件
- 启动应用服务

### PowerShell 执行策略问题

如果在 Windows 上运行 PowerShell 脚本时遇到「禁止运行脚本」的错误，请以管理员身份运行 PowerShell 并执行以下命令：

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

这将允许当前用户运行本地签名的脚本，解决执行权限问题。

### 手动启动方法

```bash
python -m ai_testgen.api.main
```

应用将在 `http://localhost:8000` 启动。

### Docker 部署

```bash
# 构建镜像
docker build -t ai-testgen .

# 运行容器
docker run -p 8000:8000 ai-testgen

# 或使用 docker-compose
docker-compose up -d
```

## ⚙️ 配置说明

### 环境变量

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| `QWEN_API_KEY` | 通义千问API密钥 | - |
| `QIANFAN_API_KEY` | 百度千帆API密钥 | - |
| `QIANFAN_SECRET_KEY` | 百度千帆Secret Key | - |
| `DOBAO_API_KEY` | 豆包大模型API密钥 | - |
| `GLM_API_KEY` | 智谱GLM模型API密钥 | - |
| `MAX_COST_PER_DAY` | 每日最大成本（元） | 100.0 |
| `ENABLE_SANITIZATION` | 启用脱敏 | true |
| `LOG_LEVEL` | 日志级别 | INFO |

详细配置请参考 [config/settings.py](config/settings.py)。

## 📚 API文档

启动应用后，访问以下地址查看API文档：

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### 主要API端点

#### 生成测试用例

```bash
POST /api/v1/test-cases/generate
Content-Type: application/json

{
  "requirement_text": "用户应该能够通过用户名和密码登录系统",
  "test_type": "functional",
  "priority": "high"
}
```

#### 批量生成测试用例

```bash
POST /api/v1/test-cases/batch-generate
Content-Type: application/json

{
  "requirements": [
    "用户应该能够通过用户名和密码登录系统",
    "用户应该能够重置密码"
  ],
  "test_type": "functional",
  "priority": "high"
}
```

#### 验证测试用例

```bash
POST /api/v1/test-cases/validate
Content-Type: application/json

{
  "test_case": {
    "id": "TC-001",
    "title": "用户登录测试",
    "steps": [...]
  }
}
```

## 🛠️ 开发指南

### 代码规范

项目使用以下工具保证代码质量：

```bash
# 代码格式化
black .

# 代码检查
flake8 .

# 类型检查
mypy .

# 导入排序
isort .
```

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_generator.py

# 生成覆盖率报告
pytest --cov=ai_testgen --cov-report=html
```

### 添加新的AI模型适配器

1. 继承 `BaseAIAdapter` 类
2. 实现 `chat()` 和 `chat_with_messages()` 方法
3. 在 `adapters/__init__.py` 中导出
4. 在配置中添加模型信息

示例：

```python
from adapters.base_adapter import BaseAIAdapter, ChatResponse
from typing import Optional, Dict, Any
import requests

class MyModelAdapter(BaseAIAdapter):
    def __init__(self, api_key: str, model_name: str = "my-model"):
        super().__init__(api_key=api_key, model_name=model_name)

    def chat(self, prompt: str, **kwargs) -> ChatResponse:
        messages = [{"role": "user", "content": prompt}]
        return self.chat_with_messages(messages, **kwargs)

    def chat_with_messages(self, messages: list[Dict[str, str]], **kwargs) -> ChatResponse:
        # 实现你的调用逻辑
        # 构建请求参数
        payload = {
            "model": self.model_name,
            "messages": messages,
            "temperature": kwargs.get("temperature", 0.7)
        }
        
        # 发送请求
        response = requests.post(
            "https://api.example.com/chat/completions",
            json=payload,
            headers={"Authorization": f"Bearer {self.api_key}"}
        )
        
        # 解析响应
        data = response.json()
        content = data["choices"][0]["message"]["content"]
        
        return ChatResponse(
            content=content,
            model=self.model_name,
            usage=data.get("usage", {})
        )
```

### 已支持的AI模型

- **通义千问**：通过 QwenAdapter 实现
- **百度千帆**：通过 QianfanAdapter 实现
- **豆包大模型**：通过 DoubaoAdapter 实现

## 🚢 部署指南

### 生产环境部署

使用提供的部署脚本：

```bash
bash scripts/deploy.sh -e prod -d
```

### Docker Compose 部署

```bash
# 启动所有服务
docker-compose up -d

# 查看日志
docker-compose logs -f

# 停止服务
docker-compose down
```

### 监控和日志

- **Prometheus**: `http://localhost:9090`
- **Grafana**: `http://localhost:3000` (admin/admin)
- **应用日志**: `./logs/ai_testgen_api.log`

## ❓ 常见问题

### Q: 如何添加新的脱敏规则？

A: 编辑 `config/security_rules.yaml` 文件，添加自定义规则。

### Q: 如何调整成本限制？

A: 在 `.env` 文件中设置 `MAX_COST_PER_DAY` 环境变量。

### Q: 支持哪些文档格式？

A: 目前支持 XMind、Word (.docx)、PDF、Excel (.xlsx) 格式。

### Q: 如何生成成本报告？

A: 运行 `python scripts/cost_report.py` 脚本。

## 📄 许可证

本项目采用 MIT 许可证。详见 [LICENSE](LICENSE) 文件。

## 🤝 贡献指南

欢迎贡献代码！请遵循以下步骤：

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

## 📞 联系方式

- 项目主页: https://github.com/your-org/ai-testgen
- 问题反馈: https://github.com/your-org/ai-testgen/issues
- 邮箱: support@example.com

## 🙏 致谢

感谢所有为本项目做出贡献的开发者！

---

**注意**: 本项目仅供学习和研究使用，请勿用于非法用途。
