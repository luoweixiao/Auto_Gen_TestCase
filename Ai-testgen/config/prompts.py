"""
Prompt模板库
支持业务域定制化测试用例生成
"""
from typing import Dict, Any
from enum import Enum


class PromptType(Enum):
    """Prompt类型枚举"""
    REQUIREMENT_ANALYSIS = "requirement_analysis"
    TEST_CASE_GENERATION = "test_case_generation"
    TEST_CASE_OPTIMIZATION = "test_case_optimization"
    TEST_CASE_REVIEW = "test_case_review"
    DOMAIN_CUSTOM = "domain_custom"


# 基础Prompt模板
PROMPT_TEMPLATES: Dict[str, str] = {
    PromptType.REQUIREMENT_ANALYSIS.value: """
你是一个专业的需求分析师。请分析以下需求文档，提取关键信息：

需求内容：
{requirement_text}

请按以下格式输出：
1. 需求概述
2. 功能点列表
3. 业务规则
4. 前置条件
5. 后置条件
6. 异常场景
7. 测试关注点
""",

    PromptType.TEST_CASE_GENERATION.value: """
你是一个专业的测试用例设计专家。基于以下需求信息，生成完整的测试用例：

需求信息：
{requirement_info}

测试用例要求：
1. 每个测试用例必须包含：用例编号、用例标题、前置条件、测试步骤、预期结果、优先级
2. 覆盖正常场景、异常场景、边界场景
3. 用例标题简洁明了，能够清晰描述测试内容
4. 测试步骤具体可执行
5. 预期结果明确具体

请以JSON格式输出测试用例列表，格式如下：
{{
  "test_cases": [
    {{
      "case_id": "TC001",
      "title": "测试用例标题",
      "priority": "P0/P1/P2",
      "preconditions": ["前置条件1", "前置条件2"],
      "test_steps": [
        {{"step": 1, "action": "操作描述", "expected": "预期结果"}}
      ],
      "postconditions": ["后置条件"],
      "tags": ["标签1", "标签2"]
    }}
  ]
}}
""",

    PromptType.TEST_CASE_OPTIMIZATION.value: """
你是一个测试用例优化专家。请审查并优化以下测试用例：

原始测试用例：
{test_cases}

优化要求：
1. 检查用例的完整性和准确性
2. 优化用例的覆盖范围
3. 识别冗余或重复的用例
4. 补充缺失的测试场景
5. 改进测试步骤的可读性和可执行性

请输出优化后的测试用例JSON格式，并说明优化建议。
""",

    PromptType.TEST_CASE_REVIEW.value: """
你是一个测试用例评审专家。请评审以下测试用例：

测试用例：
{test_cases}

评审维度：
1. 用例完整性
2. 测试覆盖率
3. 用例可执行性
4. 优先级合理性
5. 步骤清晰度

请提供详细的评审意见和改进建议。
"""
}


# 业务域定制化Prompt
DOMAIN_PROMPTS: Dict[str, str] = {
    "web_app": """
Web应用测试用例生成要求：
1. 关注浏览器兼容性
2. 关注响应式布局
3. 关注页面加载性能
4. 关注表单验证
5. 关注用户权限控制
""",

    "mobile_app": """
移动应用测试用例生成要求：
1. 关注不同设备适配
2. 关注网络环境变化
3. 关注应用生命周期
4. 关注推送通知
5. 关注离线功能
""",

    "api": """
API测试用例生成要求：
1. 关注请求参数验证
2. 关注响应状态码
3. 关注数据格式校验
4. 关注接口性能
5. 关注错误处理
""",

    "database": """
数据库测试用例生成要求：
1. 关注数据一致性
2. 关注事务完整性
3. 关注并发访问
4. 关注性能指标
5. 关注数据安全性
"""
}


def get_prompt_template(prompt_type: PromptType, **kwargs) -> str:
    """
    获取Prompt模板

    Args:
        prompt_type: Prompt类型
        **kwargs: 模板变量

    Returns:
        格式化后的Prompt字符串
    """
    template = PROMPT_TEMPLATES.get(prompt_type.value, "")
    if not template:
        raise ValueError(f"未找到Prompt模板: {prompt_type.value}")

    return template.format(**kwargs)


def get_domain_prompt(domain: str) -> str:
    """
    获取业务域定制Prompt

    Args:
        domain: 业务域名称

    Returns:
        业务域Prompt字符串
    """
    return DOMAIN_PROMPTS.get(domain, "")


def combine_prompts(base_prompt: str, domain_prompt: str = "") -> str:
    """
    组合基础Prompt和业务域Prompt

    Args:
        base_prompt: 基础Prompt
        domain_prompt: 业务域Prompt

    Returns:
        组合后的Prompt
    """
    if domain_prompt:
        return f"{base_prompt}\n\n业务域特殊要求：\n{domain_prompt}"
    return base_prompt
