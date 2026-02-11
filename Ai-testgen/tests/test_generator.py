"""
生成器模块测试

测试测试用例生成功能
"""
import pytest
import json
import time
from pathlib import Path
from typing import Dict, Any, List
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime

from models.requirement import Requirement, RequirementAnalysis, RequirementType, RequirementPriority
from models.test_case import TestCase, TestCaseGenerationResult, TestCasePriority, TestCaseType
from core.generator import (
    TestCaseGenerator,
    GenerationStrategy,
    StandardGenerationStrategy,
    OptimizedGenerationStrategy
)
from core.validator import TestCaseValidator
from core.cost_tracker import CostTracker
from adapters.base_adapter import BaseAIAdapter, ChatResponse


# ==============================================================================
# Mock AI Adapter
# ==============================================================================

class MockAIAdapter(BaseAIAdapter):
    """
    模拟AI适配器
    
    用于测试，避免实际调用API。
    """
    
    def __init__(self, api_key: str = "test_key", model_name: str = "test-model"):
        super().__init__(api_key=api_key, model_name=model_name)
        self._call_count = 0
        self._responses = []
    
    def set_response(self, response_data: Dict[str, Any]):
        """
        设置模拟响应
        
        Args:
            response_data: 响应数据
        """
        self._responses.append(response_data)
    
    def chat(
        self,
        prompt: str,
        temperature: float = 0.7,
        max_tokens: int = None,
        **kwargs
    ) -> ChatResponse:
        """
        模拟AI聊天响应
        
        Args:
            prompt: 提示词
            temperature: 温度参数
            max_tokens: 最大token数
            **kwargs: 其他参数
            
        Returns:
            ChatResponse对象
        """
        self._call_count += 1
        
        # 返回预设的响应或默认响应
        if self._responses:
            response_data = self._responses.pop(0)
            content = json.dumps(response_data, ensure_ascii=False)
        else:
            # 默认响应
            content = json.dumps({
                "test_cases": [
                    {
                        "case_id": "TC001",
                        "title": "模拟测试用例",
                        "priority": "P1",
                        "preconditions": ["前置条件"],
                        "test_steps": [
                            {"step": 1, "action": "测试步骤1", "expected": "预期结果1"},
                            {"step": 2, "action": "测试步骤2", "expected": "预期结果2"}
                        ],
                        "postconditions": ["后置条件"],
                        "tags": ["测试"]
                    }
                ]
            }, ensure_ascii=False)
        
        return ChatResponse(
            content=content,
            model=self.model_name,
            usage={
                "prompt_tokens": 100,
                "completion_tokens": 200,
                "total_tokens": 300
            },
            finish_reason="stop",
            latency=0.5
        )
    
    def chat_with_messages(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = None,
        **kwargs
    ) -> ChatResponse:
        """
        模拟多轮对话响应
        
        Args:
            messages: 消息列表
            temperature: 温度参数
            max_tokens: 最大token数
            **kwargs: 其他参数
            
        Returns:
            ChatResponse对象
        """
        return self.chat(messages[-1]["content"], temperature, max_tokens, **kwargs)
    
    def get_call_count(self) -> int:
        """获取调用次数"""
        return self._call_count


# ==============================================================================
# 测试用例生成器测试类
# ==============================================================================

class TestTestCaseGenerator:
    """
    测试用例生成器测试类
    
    测试生成器的初始化、配置、用例生成等功能
    """
    
    @pytest.fixture
    def mock_adapter(self) -> MockAIAdapter:
        """
        创建模拟AI适配器
        
        Returns:
            MockAIAdapter实例
        """
        return MockAIAdapter()
    
    @pytest.fixture
    def validator(self) -> TestCaseValidator:
        """
        创建测试用例验证器
        
        Returns:
            TestCaseValidator实例
        """
        return TestCaseValidator()
    
    @pytest.fixture
    def cost_tracker(self) -> CostTracker:
        """
        创建成本追踪器
        
        Returns:
            CostTracker实例
        """
        return CostTracker()
    
    @pytest.fixture
    def generator(
        self,
        mock_adapter: MockAIAdapter,
        validator: TestCaseValidator,
        cost_tracker: CostTracker
    ) -> TestCaseGenerator:
        """
        创建测试用例生成器
        
        Args:
            mock_adapter: 模拟AI适配器
            validator: 验证器
            cost_tracker: 成本追踪器
            
        Returns:
            TestCaseGenerator实例
        """
        return TestCaseGenerator(
            adapter=mock_adapter,
            validator=validator,
            cost_tracker=cost_tracker
        )
    
    @pytest.fixture
    def sample_requirement(self) -> Requirement:
        """
        创建示例需求
        
        Returns:
            Requirement实例
        """
        return Requirement(
            id="REQ-001",
            title="用户登录功能",
            description="实现用户通过用户名和密码登录系统",
            requirement_type=RequirementType.FUNCTIONAL,
            priority=RequirementPriority.P0,
            business_rules=[
                "用户名长度为4-20个字符",
                "密码长度为6-20个字符"
            ],
            preconditions=["用户已注册"],
            postconditions=["用户成功登录"],
            exception_scenarios=["用户名不存在", "密码错误"],
            test_focus_areas=["正常登录", "异常登录"]
        )
    
    @pytest.fixture
    def sample_analysis(self) -> RequirementAnalysis:
        """
        创建示例需求分析
        
        Returns:
            RequirementAnalysis实例
        """
        return RequirementAnalysis(
            requirement_id="REQ-001",
            analysis_result={},
            summary="用户登录功能需求",
            features=["用户名密码登录", "记住密码"],
            business_rules=["用户名长度4-20字符", "密码长度6-20字符"],
            preconditions=["用户已注册"],
            postconditions=["用户成功登录"],
            exception_scenarios=["用户名不存在", "密码错误"],
            test_focus_areas=["正常登录", "异常登录"],
            confidence_score=0.95
        )
    
    def test_generator_initialization(self, mock_adapter: MockAIAdapter):
        """
        测试生成器初始化
        
        验证生成器是否正确初始化。
        
        Args:
            mock_adapter: 模拟AI适配器
        """
        generator = TestCaseGenerator(adapter=mock_adapter)
        
        assert generator.adapter is mock_adapter, "适配器应正确设置"
        assert generator.validator is not None, "验证器应存在"
        assert generator.cost_tracker is not None, "成本追踪器应存在"
        assert len(generator.strategies) > 0, "应注册至少一个策略"
    
    def test_get_available_strategies(self, generator: TestCaseGenerator):
        """
        测试获取可用策略
        
        验证策略列表的获取是否正确。
        
        Args:
            generator: 测试用例生成器
        """
        strategies = generator.get_available_strategies()
        
        assert isinstance(strategies, list), "应返回列表"
        assert len(strategies) > 0, "应至少有一个策略"
        assert "standard" in strategies, "应包含标准策略"
        assert "optimized" in strategies, "应包含优化策略"
    
    def test_register_strategy(self, generator: TestCaseGenerator):
        """
        测试注册新策略
        
        验证自定义策略的注册是否正常工作。
        
        Args:
            generator: 测试用例生成器
        """
        # 创建自定义策略
        class CustomStrategy(GenerationStrategy):
            def generate(self, requirement, analysis, adapter, domain=None):
                return []
        
        custom_strategy = CustomStrategy()
        
        # 注册策略
        generator.register_strategy("custom", custom_strategy)
        
        # 验证注册
        strategies = generator.get_available_strategies()
        assert "custom" in strategies, "应包含自定义策略"
    
    def test_generate_with_standard_strategy(
        self,
        generator: TestCaseGenerator,
        sample_requirement: Requirement,
        sample_analysis: RequirementAnalysis,
        mock_adapter: MockAIAdapter
    ):
        """
        测试使用标准策略生成测试用例
        
        验证标准策略的生成功能是否正常。
        
        Args:
            generator: 测试用例生成器
            sample_requirement: 示例需求
            sample_analysis: 示例需求分析
            mock_adapter: 模拟AI适配器
        """
        # 设置响应
        mock_adapter.set_response({
            "test_cases": [
                {
                    "case_id": "TC001",
                    "title": "用户正常登录",
                    "priority": "P0",
                    "preconditions": ["用户已注册"],
                    "test_steps": [
                        {"step": 1, "action": "打开登录页面", "expected": "页面正常显示"},
                        {"step": 2, "action": "输入用户名密码", "expected": "输入成功"},
                        {"step": 3, "action": "点击登录按钮", "expected": "登录成功"}
                    ],
                    "postconditions": ["用户成功登录"],
                    "tags": ["登录"]
                }
            ]
        })
        
        # 生成测试用例
        result = generator.generate(
            requirement=sample_requirement,
            analysis=sample_analysis,
            strategy="standard"
        )
        
        # 验证结果
        assert isinstance(result, TestCaseGenerationResult), "应返回生成结果对象"
        assert result.generation_id is not None, "应有生成ID"
        assert result.requirement_id == "REQ-001", "需求ID应正确"
        assert result.total_count >= 1, "应至少生成一个测试用例"
        assert len(result.test_cases) >= 1, "测试用例列表不应为空"
        assert result.model_used == "test-model", "模型名称应正确"
        assert result.generation_time > 0, "生成时间应大于0"
    
    def test_generate_with_optimized_strategy(
        self,
        generator: TestCaseGenerator,
        sample_requirement: Requirement,
        sample_analysis: RequirementAnalysis,
        mock_adapter: MockAIAdapter
    ):
        """
        测试使用优化策略生成测试用例
        
        验证优化策略的多轮迭代生成功能是否正常。
        
        Args:
            generator: 测试用例生成器
            sample_requirement: 示例需求
            sample_analysis: 示例需求分析
            mock_adapter: 模拟AI适配器
        """
        # 设置多个响应（用于多轮迭代）
        for i in range(3):
            mock_adapter.set_response({
                "test_cases": [
                    {
                        "case_id": f"TC00{i+1}",
                        "title": f"测试用例{i+1}",
                        "priority": "P1",
                        "preconditions": [],
                        "test_steps": [
                            {"step": 1, "action": f"步骤{i+1}", "expected": f"结果{i+1}"}
                        ],
                        "postconditions": [],
                        "tags": []
                    }
                ]
            })
        
        # 生成测试用例
        result = generator.generate(
            requirement=sample_requirement,
            analysis=sample_analysis,
            strategy="optimized"
        )
        
        # 验证结果
        assert isinstance(result, TestCaseGenerationResult), "应返回生成结果对象"
        assert result.total_count >= 1, "应至少生成一个测试用例"
    
    def test_generate_with_invalid_strategy(
        self,
        generator: TestCaseGenerator,
        sample_requirement: Requirement,
        sample_analysis: RequirementAnalysis
    ):
        """
        测试使用无效策略生成测试用例
        
        验证对无效策略的处理是否正确。
        
        Args:
            generator: 测试用例生成器
            sample_requirement: 示例需求
            sample_analysis: 示例需求分析
        """
        with pytest.raises(ValueError, match="不支持的生成策略"):
            generator.generate(
                requirement=sample_requirement,
                analysis=sample_analysis,
                strategy="invalid_strategy"
            )
    
    def test_generate_with_domain(
        self,
        generator: TestCaseGenerator,
        sample_requirement: Requirement,
        sample_analysis: RequirementAnalysis,
        mock_adapter: MockAIAdapter
    ):
        """
        测试带业务域的测试用例生成
        
        验证业务域参数是否正确传递。
        
        Args:
            generator: 测试用例生成器
            sample_requirement: 示例需求
            sample_analysis: 示例需求分析
            mock_adapter: 模拟AI适配器
        """
        mock_adapter.set_response({
            "test_cases": [
                {
                    "case_id": "TC001",
                    "title": "金融系统登录",
                    "priority": "P0",
                    "preconditions": [],
                    "test_steps": [
                        {"step": 1, "action": "步骤1", "expected": "结果1"}
                    ],
                    "postconditions": [],
                    "tags": ["金融"]
                }
            ]
        })
        
        # 生成测试用例（指定业务域）
        result = generator.generate(
            requirement=sample_requirement,
            analysis=sample_analysis,
            strategy="standard",
            domain="finance"
        )
        
        assert result.total_count >= 1, "应生成测试用例"
    
    def test_generation_result_statistics(
        self,
        generator: TestCaseGenerator,
        sample_requirement: Requirement,
        sample_analysis: RequirementAnalysis,
        mock_adapter: MockAIAdapter
    ):
        """
        测试生成结果的统计信息
        
        验证统计信息的计算是否正确。
        
        Args:
            generator: 测试用例生成器
            sample_requirement: 示例需求
            sample_analysis: 示例需求分析
            mock_adapter: 模拟AI适配器
        """
        # 设置包含不同类型测试用例的响应
        mock_adapter.set_response({
            "test_cases": [
                {
                    "case_id": "TC001",
                    "title": "正常场景测试",
                    "priority": "P0",
                    "preconditions": [],
                    "test_steps": [{"step": 1, "action": "步骤1", "expected": "结果1"}],
                    "postconditions": [],
                    "tags": []
                },
                {
                    "case_id": "TC002",
                    "title": "异常场景测试",
                    "priority": "P1",
                    "preconditions": [],
                    "test_steps": [{"step": 1, "action": "步骤1", "expected": "结果1"}],
                    "postconditions": [],
                    "tags": []
                },
                {
                    "case_id": "TC003",
                    "title": "边界值测试",
                    "priority": "P2",
                    "preconditions": [],
                    "test_steps": [{"step": 1, "action": "步骤1", "expected": "结果1"}],
                    "postconditions": [],
                    "tags": []
                }
            ]
        })
        
        # 生成测试用例
        result = generator.generate(
            requirement=sample_requirement,
            analysis=sample_analysis,
            strategy="standard"
        )
        
        # 验证统计信息
        assert result.total_count == 3, "总数应为3"
        assert result.normal_cases >= 1, "正常场景用例数应至少为1"
        assert result.exception_cases >= 1, "异常场景用例数应至少为1"
        assert result.boundary_cases >= 1, "边界场景用例数应至少为1"


# ==============================================================================
# 标准生成策略测试类
# ==============================================================================

class TestStandardGenerationStrategy:
    """
    标准生成策略测试类
    
    测试标准策略的各个功能点
    """
    
    @pytest.fixture
    def strategy(self) -> StandardGenerationStrategy:
        """
        创建标准生成策略
        
        Returns:
            StandardGenerationStrategy实例
        """
        return StandardGenerationStrategy(validator=TestCaseValidator())
    
    @pytest.fixture
    def mock_adapter(self) -> MockAIAdapter:
        """
        创建模拟AI适配器
        
        Returns:
            MockAIAdapter实例
        """
        return MockAIAdapter()
    
    @pytest.fixture
    def sample_requirement(self) -> Requirement:
        """
        创建示例需求
        
        Returns:
            Requirement实例
        """
        return Requirement(
            id="REQ-001",
            title="用户登录功能",
            description="实现用户通过用户名和密码登录系统",
            requirement_type=RequirementType.FUNCTIONAL,
            priority=RequirementPriority.P0
        )
    
    @pytest.fixture
    def sample_analysis(self) -> RequirementAnalysis:
        """
        创建示例需求分析
        
        Returns:
            RequirementAnalysis实例
        """
        return RequirementAnalysis(
            requirement_id="REQ-001",
            analysis_result={},
            summary="用户登录功能需求",
            features=["用户名密码登录"],
            business_rules=["用户名长度4-20字符"],
            preconditions=["用户已注册"],
            postconditions=["用户成功登录"],
            exception_scenarios=["用户名不存在"],
            test_focus_areas=["正常登录"],
            confidence_score=0.95
        )
    
    def test_generate_success(
        self,
        strategy: StandardGenerationStrategy,
        mock_adapter: MockAIAdapter,
        sample_requirement: Requirement,
        sample_analysis: RequirementAnalysis
    ):
        """
        测试成功生成测试用例
        
        验证标准策略的生成流程是否正常。
        
        Args:
            strategy: 标准生成策略
            mock_adapter: 模拟AI适配器
            sample_requirement: 示例需求
            sample_analysis: 示例需求分析
        """
        # 设置响应
        mock_adapter.set_response({
            "test_cases": [
                {
                    "case_id": "TC001",
                    "title": "用户正常登录",
                    "priority": "P0",
                    "preconditions": ["用户已注册"],
                    "test_steps": [
                        {"step": 1, "action": "打开登录页面", "expected": "页面正常显示"},
                        {"step": 2, "action": "输入用户名密码", "expected": "输入成功"},
                        {"step": 3, "action": "点击登录", "expected": "登录成功"}
                    ],
                    "postconditions": ["用户成功登录"],
                    "tags": ["登录"]
                }
            ]
        })
        
        # 生成测试用例
        test_cases = strategy.generate(
            requirement=sample_requirement,
            analysis=sample_analysis,
            adapter=mock_adapter
        )
        
        # 验证结果
        assert len(test_cases) >= 1, "应至少生成一个测试用例"
        assert test_cases[0].case_id == "TC001", "用例ID应正确"
        assert test_cases[0].title == "用户正常登录", "用例标题应正确"
        assert test_cases[0].priority == "P0", "优先级应正确"
        assert len(test_cases[0].test_steps) == 3, "应包含3个测试步骤"
    
    def test_build_requirement_info(
        self,
        strategy: StandardGenerationStrategy,
        sample_requirement: Requirement,
        sample_analysis: RequirementAnalysis
    ):
        """
        测试构建需求信息
        
        验证需求信息的格式化是否正确。
        
        Args:
            strategy: 标准生成策略
            sample_requirement: 示例需求
            sample_analysis: 示例需求分析
        """
        info = strategy._build_requirement_info(sample_requirement, sample_analysis)
        
        assert isinstance(info, str), "应返回字符串"
        assert "REQ-001" in info, "应包含需求ID"
        assert "用户登录功能" in info, "应包含需求标题"
        assert "用户名密码登录" in info, "应包含功能点"
        assert "用户已注册" in info, "应包含前置条件"
    
    def test_parse_test_cases(
        self,
        strategy: StandardGenerationStrategy,
        sample_requirement: Requirement
    ):
        """
        测试解析测试用例
        
        验证从AI响应解析测试用例的功能是否正常。
        
        Args:
            strategy: 标准生成策略
            sample_requirement: 示例需求
        """
        response_data = {
            "test_cases": [
                {
                    "case_id": "TC001",
                    "title": "测试用例1",
                    "priority": "P0",
                    "preconditions": ["条件1"],
                    "test_steps": [
                        {"step": 1, "action": "操作1", "expected": "预期1"},
                        {"step": 2, "action": "操作2", "expected": "预期2"}
                    ],
                    "postconditions": ["后置条件1"],
                    "tags": ["标签1"]
                }
            ]
        }
        
        response = json.dumps(response_data, ensure_ascii=False)
        test_cases = strategy._parse_test_cases(response, sample_requirement)
        
        assert len(test_cases) == 1, "应解析出1个测试用例"
        assert test_cases[0].case_id == "TC001", "用例ID应正确"
        assert test_cases[0].title == "测试用例1", "用例标题应正确"
        assert len(test_cases[0].test_steps) == 2, "应包含2个测试步骤"
    
    def test_parse_invalid_json(
        self,
        strategy: StandardGenerationStrategy,
        sample_requirement: Requirement
    ):
        """
        测试解析无效JSON
        
        验证对无效JSON的处理是否正确。
        
        Args:
            strategy: 标准生成策略
            sample_requirement: 示例需求
        """
        invalid_response = "这不是有效的JSON"
        test_cases = strategy._parse_test_cases(invalid_response, sample_requirement)
        
        assert len(test_cases) == 0, "无效JSON应返回空列表"


# ==============================================================================
# 优化生成策略测试类
# ==============================================================================

class TestOptimizedGenerationStrategy:
    """
    优化生成策略测试类
    
    测试优化策略的多轮迭代功能
    """
    
    @pytest.fixture
    def strategy(self) -> OptimizedGenerationStrategy:
        """
        创建优化生成策略
        
        Returns:
            OptimizedGenerationStrategy实例
        """
        return OptimizedGenerationStrategy(validator=TestCaseValidator())
    
    @pytest.fixture
    def mock_adapter(self) -> MockAIAdapter:
        """
        创建模拟AI适配器
        
        Returns:
            MockAIAdapter实例
        """
        return MockAIAdapter()
    
    @pytest.fixture
    def sample_requirement(self) -> Requirement:
        """
        创建示例需求
        
        Returns:
            Requirement实例
        """
        return Requirement(
            id="REQ-001",
            title="用户登录功能",
            description="实现用户通过用户名和密码登录系统",
            requirement_type=RequirementType.FUNCTIONAL,
            priority=RequirementPriority.P0
        )
    
    @pytest.fixture
    def sample_analysis(self) -> RequirementAnalysis:
        """
        创建示例需求分析
        
        Returns:
            RequirementAnalysis实例
        """
        return RequirementAnalysis(
            requirement_id="REQ-001",
            analysis_result={},
            summary="用户登录功能需求",
            features=["用户名密码登录"],
            business_rules=["用户名长度4-20字符"],
            preconditions=["用户已注册"],
            postconditions=["用户成功登录"],
            exception_scenarios=["用户名不存在"],
            test_focus_areas=["正常登录"],
            confidence_score=0.95
        )
    
    def test_multi_iteration_generation(
        self,
        strategy: OptimizedGenerationStrategy,
        mock_adapter: MockAIAdapter,
        sample_requirement: Requirement,
        sample_analysis: RequirementAnalysis
    ):
        """
        测试多轮迭代生成
        
        验证优化策略的多轮迭代功能是否正常。
        
        Args:
            strategy: 优化生成策略
            mock_adapter: 模拟AI适配器
            sample_requirement: 示例需求
            sample_analysis: 示例需求分析
        """
        # 设置多轮响应
        for i in range(3):
            mock_adapter.set_response({
                "test_cases": [
                    {
                        "case_id": f"TC00{i+1}",
                        "title": f"优化测试用例{i+1}",
                        "priority": "P1",
                        "preconditions": [],
                        "test_steps": [
                            {"step": 1, "action": f"步骤{i+1}", "expected": f"结果{i+1}"}
                        ],
                        "postconditions": [],
                        "tags": []
                    }
                ]
            })
        
        # 生成测试用例
        test_cases = strategy.generate(
            requirement=sample_requirement,
            analysis=sample_analysis,
            adapter=mock_adapter
        )
        
        # 验证结果
        assert len(test_cases) >= 1, "应至少生成一个测试用例"
        assert mock_adapter.get_call_count() >= 1, "应至少调用一次AI"
    
    def test_max_iterations_limit(
        self,
        strategy: OptimizedGenerationStrategy,
        mock_adapter: MockAIAdapter,
        sample_requirement: Requirement,
        sample_analysis: RequirementAnalysis
    ):
        """
        测试最大迭代次数限制
        
        验证优化策略是否遵守最大迭代次数限制。
        
        Args:
            strategy: 优化生成策略
            mock_adapter: 模拟AI适配器
            sample_requirement: 示例需求
            sample_analysis: 示例需求分析
        """
        # 设置响应
        mock_adapter.set_response({
            "test_cases": [
                {
                    "case_id": "TC001",
                    "title": "测试用例",
                    "priority": "P1",
                    "preconditions": [],
                    "test_steps": [
                        {"step": 1, "action": "步骤1", "expected": "结果1"}
                    ],
                    "postconditions": [],
                    "tags": []
                }
            ]
        })
        
        # 生成测试用例
        test_cases = strategy.generate(
            requirement=sample_requirement,
            analysis=sample_analysis,
            adapter=mock_adapter
        )
        
        # 验证调用次数不超过最大迭代次数
        assert mock_adapter.get_call_count() <= strategy.max_iterations, "调用次数不应超过最大迭代次数"
    
    def test_early_termination(
        self,
        strategy: OptimizedGenerationStrategy,
        mock_adapter: MockAIAdapter,
        sample_requirement: Requirement,
        sample_analysis: RequirementAnalysis
    ):
        """
        测试提前终止
        
        验证生成足够用例后是否提前终止。
        
        Args:
            strategy: 优化生成策略
            mock_adapter: 模拟AI适配器
            sample_requirement: 示例需求
            sample_analysis: 示例需求分析
        """
        # 设置响应（每次生成多个用例）
        for i in range(5):
            mock_adapter.set_response({
                "test_cases": [
                    {
                        "case_id": f"TC{i*10+1:03d}",
                        "title": f"测试用例{i*10+1}",
                        "priority": "P1",
                        "preconditions": [],
                        "test_steps": [
                            {"step": 1, "action": "步骤1", "expected": "结果1"}
                        ],
                        "postconditions": [],
                        "tags": []
                    }
                ]
            })
        
        # 生成测试用例
        test_cases = strategy.generate(
            requirement=sample_requirement,
            analysis=sample_analysis,
            adapter=mock_adapter
        )
        
        # 验证提前终止
        assert mock_adapter.get_call_count() < 5, "应提前终止迭代"


# ==============================================================================
# 验证器测试类
# ==============================================================================

class TestTestCaseValidator:
    """
    测试用例验证器测试类
    
    测试验证器的各项验证功能
    """
    
    @pytest.fixture
    def validator(self) -> TestCaseValidator:
        """
        创建验证器实例
        
        Returns:
            TestCaseValidator实例
        """
        return TestCaseValidator()
    
    @pytest.fixture
    def valid_test_case(self) -> TestCase:
        """
        创建有效的测试用例
        
        Returns:
            TestCase实例
        """
        return TestCase(
            case_id="TC001",
            title="用户正常登录测试",
            priority=TestCasePriority.P0,
            test_steps=[
                {
                    "step_number": 1,
                    "action": "打开登录页面",
                    "expected_result": "页面正常显示"
                },
                {
                    "step_number": 2,
                    "action": "输入用户名和密码",
                    "expected_result": "输入成功"
                },
                {
                    "step_number": 3,
                    "action": "点击登录按钮",
                    "expected_result": "登录成功"
                }
            ],
            preconditions=["用户已注册"],
            test_data={"username": "test", "password": "123456"},
            postconditions=["用户成功登录"],
            tags=["登录", "冒烟测试"]
        )
    
    def test_validate_valid_case(self, validator: TestCaseValidator, valid_test_case: TestCase):
        """
        测试验证有效测试用例
        
        验证有效测试用例是否能通过验证。
        
        Args:
            validator: 验证器
            valid_test_case: 有效的测试用例
        """
        result = validator.validate(valid_test_case)
        
        assert result.is_valid, "有效测试用例应通过验证"
        assert len(result.errors) == 0, "不应有错误"
        assert result.score > 80, "质量分数应较高"
    
    def test_validate_missing_title(self, validator: TestCaseValidator):
        """
        测试验证缺少标题的测试用例
        
        验证缺少标题的测试用例是否能被正确识别。
        
        Args:
            validator: 验证器
        """
        test_case = TestCase(
            case_id="TC001",
            title="",  # 空标题
            priority=TestCasePriority.P0,
            test_steps=[
                {
                    "step_number": 1,
                    "action": "操作1",
                    "expected_result": "预期1"
                }
            ]
        )
        
        result = validator.validate(test_case)
        
        assert not result.is_valid, "空标题应导致验证失败"
        assert any("标题" in error for error in result.errors), "应有标题相关的错误"
    
    def test_validate_invalid_priority(self, validator: TestCaseValidator):
        """
        测试验证无效优先级
        
        验证无效优先级是否能被正确识别。
        
        Args:
            validator: 验证器
        """
        test_case = TestCase(
            case_id="TC001",
            title="测试用例",
            priority="P4",  # 无效优先级
            test_steps=[
                {
                    "step_number": 1,
                    "action": "操作1",
                    "expected_result": "预期1"
                }
            ]
        )
        
        result = validator.validate(test_case)
        
        assert not result.is_valid, "无效优先级应导致验证失败"
        assert any("优先级" in error for error in result.errors), "应有优先级相关的错误"
    
    def test_validate_empty_test_steps(self, validator: TestCaseValidator):
        """
        测试验证空测试步骤
        
        验证空测试步骤是否能被正确识别。
        
        Args:
            validator: 验证器
        """
        test_case = TestCase(
            case_id="TC001",
            title="测试用例",
            priority=TestCasePriority.P0,
            test_steps=[]  # 空步骤
        )
        
        result = validator.validate(test_case)
        
        assert not result.is_valid, "空测试步骤应导致验证失败"
        assert any("测试步骤" in error for error in result.errors), "应有测试步骤相关的错误"
    
    def test_validate_missing_step_action(self, validator: TestCaseValidator):
        """
        测试验证缺少步骤操作
        
        验证缺少步骤操作的测试用例是否能被正确识别。
        
        Args:
            validator: 验证器
        """
        test_case = TestCase(
            case_id="TC001",
            title="测试用例",
            priority=TestCasePriority.P0,
            test_steps=[
                {
                    "step_number": 1,
                    "action": "",  # 空操作
                    "expected_result": "预期结果"
                }
            ]
        )
        
        result = validator.validate(test_case)
        
        assert not result.is_valid, "空操作应导致验证失败"
    
    def test_validate_missing_expected_result(self, validator: TestCaseValidator):
        """
        测试验证缺少预期结果
        
        验证缺少预期结果的测试用例是否能被正确识别。
        
        Args:
            validator: 验证器
        """
        test_case = TestCase(
            case_id="TC001",
            title="测试用例",
            priority=TestCasePriority.P0,
            test_steps=[
                {
                    "step_number": 1,
                    "action": "操作",
                    "expected_result": ""  # 空预期结果
                }
            ]
        )
        
        result = validator.validate(test_case)
        
        assert not result.is_valid, "空预期结果应导致验证失败"
    
    def test_calculate_score(self, validator: TestCaseValidator, valid_test_case: TestCase):
        """
        测试计算质量分数
        
        验证质量分数的计算是否正确。
        
        Args:
            validator: 验证器
            valid_test_case: 有效的测试用例
        """
        result = validator.validate(valid_test_case)
        
        assert isinstance(result.score, float), "分数应为浮点数"
        assert 0 <= result.score <= 100, "分数应在0-100范围内"
    
    def test_warnings_for_missing_optional_fields(self, validator: TestCaseValidator):
        """
        测试缺少可选字段的警告
        
        验证缺少可选字段是否会生成警告。
        
        Args:
            validator: 验证器
        """
        test_case = TestCase(
            case_id="TC001",
            title="测试用例",
            priority=TestCasePriority.P0,
            test_steps=[
                {
                    "step_number": 1,
                    "action": "操作",
                    "expected_result": "预期"
                }
            ],
            preconditions=[],  # 空前置条件
            test_data={},  # 空测试数据
            postconditions=[]  # 空后置条件
        )
        
        result = validator.validate(test_case)
        
        # 应通过验证（可选字段不影响有效性）
        assert result.is_valid, "缺少可选字段仍应通过验证"
        
        # 但应有警告
        assert len(result.warnings) > 0, "应有警告信息"


# ==============================================================================
# 成本追踪器测试类
# ==============================================================================

class TestCostTracker:
    """
    成本追踪器测试类
    
    测试成本追踪和计算功能
    """
    
    @pytest.fixture
    def tracker(self) -> CostTracker:
        """
        创建成本追踪器实例
        
        Returns:
            CostTracker实例
        """
        return CostTracker()
    
    def test_initial_cost(self, tracker: CostTracker):
        """
        测试初始成本
        
        验证初始成本是否为0。
        
        Args:
            tracker: 成本追踪器
        """
        cost_info = tracker.get_current_cost()
        
        assert cost_info["total_tokens"] == 0, "初始Token数应为0"
        assert cost_info["total_cost"] == 0.0, "初始成本应为0"
    
    def test_track_usage(self, tracker: CostTracker):
        """
        测试追踪使用量
        
        验证使用量追踪是否正确。
        
        Args:
            tracker: 成本追踪器
        """
        tracker.track_usage(input_tokens=100, output_tokens=200, cost=0.01)
        
        cost_info = tracker.get_current_cost()
        
        assert cost_info["total_tokens"] == 300, "Token总数应正确"
        assert cost_info["total_cost"] == 0.01, "总成本应正确"
    
    def test_multiple_trackings(self, tracker: CostTracker):
        """
        测试多次追踪
        
        验证多次追踪的累计是否正确。
        
        Args:
            tracker: 成本追踪器
        """
        tracker.track_usage(input_tokens=100, output_tokens=200, cost=0.01)
        tracker.track_usage(input_tokens=150, output_tokens=250, cost=0.015)
        tracker.track_usage(input_tokens=200, output_tokens=300, cost=0.02)
        
        cost_info = tracker.get_current_cost()
        
        assert cost_info["total_tokens"] == 1200, "Token总数应正确"
        assert cost_info["total_cost"] == 0.045, "总成本应正确"
    
    def test_reset(self, tracker: CostTracker):
        """
        测试重置追踪器
        
        验证重置功能是否正常。
        
        Args:
            tracker: 成本追踪器
        """
        tracker.track_usage(input_tokens=100, output_tokens=200, cost=0.01)
        
        tracker.reset()
        
        cost_info = tracker.get_current_cost()
        
        assert cost_info["total_tokens"] == 0, "重置后Token数应为0"
        assert cost_info["total_cost"] == 0.0, "重置后成本应为0"
    
    def test_get_usage_history(self, tracker: CostTracker):
        """
        测试获取使用历史
        
        验证使用历史的记录是否正确。
        
        Args:
            tracker: 成本追踪器
        """
        tracker.track_usage(input_tokens=100, output_tokens=200, cost=0.01)
        tracker.track_usage(input_tokens=150, output_tokens=250, cost=0.015)
        
        history = tracker.get_usage_history()
        
        assert len(history) == 2, "应有2条历史记录"
        assert all("timestamp" in record for record in history), "每条记录应包含时间戳"
        assert all("tokens" in record for record in history), "每条记录应包含Token数"
        assert all("cost" in record for record in history), "每条记录��包含成本"
