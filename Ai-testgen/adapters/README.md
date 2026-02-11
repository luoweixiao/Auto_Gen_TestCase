# AI适配器模块使用指南

本模块提供了多种AI模型和文档解析器的统一接口。

## 模块结构

```
adapters/
├── __init__.py           # 模块初始化
├── base_adapter.py       # AI模型抽象基类
├── qwen_adapter.py       # 通义千问适配器（百炼API）
├── qianfan_adapter.py    # 百度千帆适配器（预留）
├── xmind_parser.py       # XMind解析器
└── document_parser.py    # Word/PDF解析器
```

## 使用示例

### 1. 通义千问适配器

```python
from adapters.qwen_adapter import QwenAdapter

# 初始化适配器
adapter = QwenAdapter(
    api_key="your-api-key",
    model_name="qwen-plus"
)

# 单轮对话
response = adapter.chat("你好，请生成一个测试用例")
print(response.content)

# 多轮对话
messages = [
    {"role": "system", "content": "你是一个测试用例生成专家"},
    {"role": "user", "content": "生成登录功能的测试用例"}
]
response = adapter.chat_with_messages(messages)
print(response.content)

# 查看Token使用情况
print(f"输入Token: {response.usage.get('prompt_tokens')}")
print(f"输出Token: {response.usage.get('completion_tokens')}")

# 计算成本
cost = adapter.calculate_cost(
    input_tokens=response.usage.get('prompt_tokens', 0),
    output_tokens=response.usage.get('completion_tokens', 0)
)
print(f"成本: {cost} 元")
```

### 2. 百度千帆适配器（预留）

```python
from adapters.qianfan_adapter import QianfanAdapter

# 注意：当前为预留实现，需要完成以下工作：
# 1. 安装百度千帆SDK: pip install qianfan
# 2. 实现API认证逻辑
# 3. 实现对话接口

adapter = QianfanAdapter(
    api_key="your-api-key",
    secret_key="your-secret-key",
    model_name="ERNIE-Bot-4"
)
```

### 3. XMind解析器

```python
from adapters.xmind_parser import XMindParser

# 初始化解析器
parser = XMindParser()

# 解析XMind文件
doc = parser.parse("path/to/your.xmind")

# 获取文档标题
print(f"文档标题: {doc.title}")

# 获取所有文本
all_text = doc.get_all_text()
print(f"所有文本:\n{all_text}")

# 转换为Markdown格式
markdown = parser.parse_to_markdown("path/to/your.xmind")
print(f"Markdown格式:\n{markdown}")

# 提取需求信息
requirements = doc.extract_requirements()
for req in requirements:
    print(f"需求: {req['title']}")
    print(f"描述: {req['description']}\n")
```

### 4. 文档解析器

```python
from adapters.document_parser import DocumentParser

# 初始化解析器
parser = DocumentParser()

# 解析Word文档
doc_content = parser.parse("path/to/document.docx")
print(f"标题: {doc_content.title}")
print(f"内容:\n{doc_content.text}")

# 解析PDF文档
doc_content = parser.parse("path/to/document.pdf")
print(f"标题: {doc_content.title}")
print(f"页数: {len(doc_content.pages)}")

# 提取需求信息
requirements = parser.extract_requirements("path/to/document.docx")
for req in requirements:
    print(f"需求: {req['title']}")
    print(f"描述: {req['description']}\n")

# 获取文档信息
info = parser.get_document_info("path/to/document.docx")
print(f"文件名: {info['file_name']}")
print(f"文件大小: {info['file_size']} bytes")
print(f"字数: {info['word_count']}")
```

## 依赖安装

### 通义千问适配器
```bash
pip install requests
```

### XMind解析器
```bash
# 无需额外依赖，使用Python标准库
```

### 文档解析器
```bash
pip install python-docx PyPDF2
```

## 配置说明

### 通义千问配置
在 `.env` 文件中配置：
```
QWEN_API_KEY=your-api-key
QWEN_API_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
QWEN_MODEL=qwen-plus
```

### 百度千帆配置（预留）
在 `.env` 文件中配置：
```
QIANFAN_API_KEY=your-api-key
QIANFAN_SECRET_KEY=your-secret-key
QIANFAN_MODEL=ERNIE-Bot-4
```

## 错误处理

所有适配器都提供了统一的错误处理：

```python
from adapters.qwen_adapter import QwenAdapter
from adapters.base_adapter import APIError

adapter = QwenAdapter(api_key="your-api-key", model_name="qwen-plus")

try:
    response = adapter.chat("生成测试用例")
    print(response.content)
except APIError as e:
    print(f"API调用失败: {e.message}")
    print(f"状态码: {e.status_code}")
    print(f"错误码: {e.error_code}")
except Exception as e:
    print(f"未知错误: {e}")
```

## 扩展开发

### 创建新的AI适配器

继承 `BaseAIAdapter` 并实现抽象方法：

```python
from adapters.base_adapter import BaseAIAdapter, ChatResponse

class MyAIAdapter(BaseAIAdapter):
    def __init__(self, api_key: str, model_name: str, **kwargs):
        super().__init__(api_key, model_name, **kwargs)
    
    def chat(self, prompt: str, temperature: float = 0.7, **kwargs) -> ChatResponse:
        # 实现单轮对话逻辑
        pass
    
    def chat_with_messages(self, messages: list, **kwargs) -> ChatResponse:
        # 实现多轮对话逻辑
        pass
    
    def calculate_cost(self, input_tokens: int, output_tokens: int) -> float:
        # 实现成本计算逻辑
        return 0.0
```

## 注意事项

1. **通义千问适配器**：已完全实现，可直接使用
2. **百度千帆适配器**：当前为预留实现，需要完成SDK集成
3. **文档解析器**：需要安装额外的依赖库（python-docx、PyPDF2）
4. **XMind解析器**：使用Python标准库，无需额外依赖
5. 所有文件都包含完整的文档字符串和类型注解

## 企业级标准

本模块遵循以下企业级Python项目标准：

- 完整的类型注解（Type Hints）
- 详细的文档字符串（Docstrings）
- 统一的异常处理
- 配置验证
- 成本追踪
- 日志记录支持
- 代码可测试性
- 遵循PEP 8编码规范
