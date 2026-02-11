# 测试说明

本目录包含AI TestGen项目的所有测试文件。

## 测试文件结构

```
tests/
├── __init__.py           # Python包初始化文件
├── conftest.py           # pytest配置文件，包含fixtures和全局配置
├── test_security.py      # 安全模块测试
└── test_generator.py     # 生成器模块测试
```

## 测试覆盖范围

### conftest.py
提供以下fixtures:
- `project_root_path` - 项目根目录路径
- `temp_dir` - 临时目录（测试后自动清理）
- `temp_file` - 临时文件
- `mock_settings` - 模拟配置对象
- `sample_requirement` - 示例需求数据
- `sample_requirement_analysis` - 示例需求分析结果
- `sample_test_case` - 示例测试用例数据
- `sample_test_cases` - 示例测试用例列表
- `mock_ai_adapter` - 模拟AI适配器
- `sample_sensitive_text` - 示例包含敏感信息的文本
- `sample_audit_event_data` - 示例审计事件数据
- `mock_vault_config` - 模拟保险库配置
- `mock_logger` - 模拟日志记录器
- `time_now` / `time_yesterday` / `time_tomorrow` - 时间相关fixtures

### test_security.py
安全模块测试，包含以下测试类:

#### TestDataSanitizer
- 测试默认规则加载
- 测试身份证号脱敏
- 测试手机号脱敏
- 测试邮箱脱敏
- 测试银行卡号脱敏
- 测试API密钥脱敏
- 测试Token脱敏
- 测试内网IP脱敏
- 测试多种敏感数据同时脱敏
- 测试空文本脱敏
- 测试无敏感信息文本脱敏
- 测试字典数据脱敏
- 测试字典数据脱敏（跳过指定键）
- 测试敏感数据检查
- 测试添加自定义规则
- 测试移除规则
- 测试启用/禁用规则
- 测试脱敏结果属性
- 测试规则优先级排序

#### TestAuditLogger
- 测试记录API调用
- 测试记录安全事件
- 测试不同日志级别的记录
- 测试查询审计事件
- 测试按操作类型查询
- 测试获取统计信息
- 测试审计事件序列化
- 测试禁用的审计日志记录器
- 测试审计日志配置默认值

#### TestSecureVault
- 测试存储密钥
- 测试检索密钥
- 测试检索不存在的密钥
- 测试获取密钥信息
- 测试列出密钥
- 测试更新密钥
- 测试删除密钥
- 测试轮换密钥
- 测试撤销密钥
- 测试密钥过期
- 测试检查需要轮换的密钥
- 测试自动轮换密钥
- 测试生成密码
- 测试生成API密钥
- 测试获取访问日志
- 测试导出密钥

#### TestEncryptionProvider
- 测试加密和解密
- 测试生成密钥
- 测试不同主密钥

### test_generator.py
生成器模块测试，包含以下测试类:

#### TestTestCaseGenerator
- 测试生成器初始化
- 测试获取可用策略
- 测试注册新策略
- 测试使用标准策略生成测试用例
- 测试使用优化策略生成测试用例
- 测试使用无效策略生成测试用例
- 测试带业务域的测试用例生成
- 测试生成结果的统计信息

#### TestStandardGenerationStrategy
- 测试成功生成测试用例
- 测试构建需求信息
- 测试解析测试用例
- 测试解析无效JSON

#### TestOptimizedGenerationStrategy
- 测试多轮迭代生成
- 测试最大迭代次数限制
- 测试提前终止

#### TestTestCaseValidator
- 测试验证有效测试用例
- 测试验证缺少标题的测试用例
- 测试验证无效优先级
- 测试验证空测试步骤
- 测试验证缺少步骤操作
- 测试验证缺少预期结果
- 测试计算质量分数
- 测试缺少可选字段的警告

#### TestCostTracker
- 测试初始成本
- 测试追踪使用量
- 测试多次追踪
- 测试重置追踪器
- 测试获取使用历史

## 运行测试

### 安装依赖
```bash
cd /d/UI-TARS/Playwright/Ai-testgen
pip install -r requirements.txt
```

### 运行所有测试
```bash
cd /d/UI-TARS/Playwright/Ai-testgen
pytest tests/ -v
```

### 运行特定测试文件
```bash
# 运行安全模块测试
pytest tests/test_security.py -v

# 运行生成器模块测试
pytest tests/test_generator.py -v
```

### 运行特定测试类
```bash
# 运行脱敏器测试
pytest tests/test_security.py::TestDataSanitizer -v

# 运行生成器测试
pytest tests/test_generator.py::TestTestCaseGenerator -v
```

### 运行特定测试方法
```bash
# 运行单个测试
pytest tests/test_security.py::TestDataSanitizer::test_sanitize_id_card -v
```

### 使用标记运行测试
```bash
# 运行单元测试
pytest tests/ -m unit -v

# 运行集成测试
pytest tests/ -m integration -v

# 运行安全相关测试
pytest tests/ -m security -v

# 运行脱敏相关测试
pytest tests/ -m sanitization -v

# 运行密钥库相关测试
pytest tests/ -m vault -v
```

### 查看测试覆盖率
```bash
# 安装pytest-cov
pip install pytest-cov

# 运行测试并生成覆盖率报告
pytest tests/ --cov=. --cov-report=html

# 查看覆盖率报告
open htmlcov/index.html
```

### 其他有用的pytest选项
```bash
# 显示详细输出
pytest tests/ -v -s

# 只运行失败的测试
pytest tests/ --lf

# 并行运行测试（需要pytest-xdist）
pip install pytest-xdist
pytest tests/ -n auto

# 显示最慢的10个测试
pytest tests/ --durations=10

# 停止在第一个失败处
pytest tests/ -x

# 在失败时进入调试器
pytest tests/ --pdb
```

## 测试最佳实践

1. **使用fixtures**: 利用conftest.py中提供的fixtures来避免重复代码
2. **隔离测试**: 每个测试应该独立运行，不依赖于其他测试
3. **使用mock**: 对于外部依赖（如API调用），使用mock来避免实际调用
4. **清理资源**: 使用temp_dir fixture确保测试后清理临时文件
5. **有意义的断言**: 每个测试应该有清晰、有意义的断言
6. **测试边界条件**: 测试正常情况、边界条件和异常情况
7. **保持测试快速**: 避免在测试中使用sleep或长时间等待

## 环境变量

测试会自动设置以下环境变量:
- `PYTHONPATH` - 项目根目录
- `ENVIRONMENT` - test
- `DEBUG` - True
- `TEST_VAULT_MASTER_KEY` - 测试用主密钥

如需使用真实的API密钥运行测试，请设置:
```bash
export QWEN_API_KEY="your_api_key_here"
```

## 注意事项

1. 所有测试都使用模拟数据，不会调用真实的API
2. 临时文件和目录会在测试后自动清理
3. 某些测试需要特定的环境变量，请参考conftest.py中的配置
4. 测试覆盖了主要功能，但不保证100%的代码覆盖率

## 添加新测试

1. 在对应的测试文件中添加新的测试类或测试方法
2. 使用描述性的测试名称
3. 添加必要的文档字符串
4. 使用适当的fixtures
5. 添加断言来验证预期行为
6. 确保测试独立且可重复运行

## 故障排除

### 导入错误
如果遇到导入错误，请确保:
- 在项目根目录运行测试
- PYTHONPATH已正确设置
- 所有依赖已安装

### 测试失败
如果测试失败:
- 查看详细的错误信息（使用-v选项）
- 检查是否有环境变量缺失
- 确认依赖版本是否正确
- 查看是否有临时文件权限问题

### 性能问题
如果测试运行缓慢:
- 使用并行测试运行（pytest-xdist）
- 检查是否有不必要的外部调用
- 优化fixtures的设置和清理
