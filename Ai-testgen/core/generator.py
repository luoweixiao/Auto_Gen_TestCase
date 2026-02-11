"""
测试用例生成主流程
使用策略模式支持多种生成策略
"""
import time
import uuid
from abc import ABC, abstractmethod
from typing import List, Optional, Dict, Any
from datetime import datetime

from models.requirement import Requirement, RequirementAnalysis
from models.test_case import TestCase, TestCaseGenerationResult
from adapters.base_adapter import BaseAIAdapter
from config.prompts import PromptType, get_prompt_template, get_domain_prompt, combine_prompts
from config.settings import settings
from core.validator import TestCaseValidator
from core.cost_tracker import CostTracker


class GenerationStrategy(ABC):
    """生成策略抽象基类"""

    @abstractmethod
    def generate(
        self,
        requirement: Requirement,
        analysis: RequirementAnalysis,
        adapter: BaseAIAdapter,
        domain: Optional[str] = None
    ) -> List[TestCase]:
        """生成测试用例"""
        pass


class StandardGenerationStrategy(GenerationStrategy):
    """标准生成策略"""

    def __init__(self, validator: TestCaseValidator):
        self.validator = validator

    def generate(
        self,
        requirement: Requirement,
        analysis: RequirementAnalysis,
        adapter: BaseAIAdapter,
        domain: Optional[str] = None
    ) -> List[TestCase]:
        """使用标准策略生成测试用例"""
        # 构建需求信息
        requirement_info = self._build_requirement_info(requirement, analysis)

        # 获取并组合Prompt
        base_prompt = get_prompt_template(
            PromptType.TEST_CASE_GENERATION,
            requirement_info=requirement_info
        )
        domain_prompt = get_domain_prompt(domain) if domain else ""
        final_prompt = combine_prompts(base_prompt, domain_prompt)

        # 调用AI模型生成测试用例
        response = adapter.chat(final_prompt)

        # 解析响应并创建测试用例
        test_cases = self._parse_test_cases(response, requirement)

        # 验证测试用例质量
        validated_cases = []
        for case in test_cases:
            validation_result = self.validator.validate(case)
            if validation_result.is_valid:
                validated_cases.append(case)
            else:
                # 记录验证失败信息
                print(f"测试用例 {case.case_id} 验证失败: {validation_result.errors}")

        return validated_cases

    def _build_requirement_info(self, requirement: Requirement, analysis: RequirementAnalysis) -> str:
        """构建需求信息字符串"""
        info = f"""
需求ID: {requirement.id}
需求标题: {requirement.title}
需求描述: {requirement.description}

需求分析结果:
- 需求概述: {analysis.summary}
- 功能点: {', '.join(analysis.features)}
- 业务规则: {', '.join(analysis.business_rules)}
- 前置条件: {', '.join(analysis.preconditions)}
- 后置条件: {', '.join(analysis.postconditions)}
- 异常场景: {', '.join(analysis.exception_scenarios)}
- 测试关注点: {', '.join(analysis.test_focus_areas)}
"""
        return info

    def _parse_test_cases(self, response: str, requirement: Requirement) -> List[TestCase]:
        """解析AI响应为测试用例对象"""
        # 这里需要实现JSON解析逻辑
        # 简化实现，实际应该使用json.loads并处理异常
        import json

        try:
            data = json.loads(response)
            test_cases_data = data.get("test_cases", [])

            test_cases = []
            for idx, case_data in enumerate(test_cases_data, 1):
                test_case = TestCase(
                    case_id=case_data.get("case_id", f"TC{idx:03d}"),
                    title=case_data.get("title", ""),
                    priority=case_data.get("priority", "P1"),
                    preconditions=case_data.get("preconditions", []),
                    test_steps=self._parse_test_steps(case_data.get("test_steps", [])),
                    postconditions=case_data.get("postconditions", []),
                    requirement_id=requirement.id,
                    requirement_title=requirement.title,
                    tags=case_data.get("tags", [])
                )
                test_cases.append(test_case)

            return test_cases
        except json.JSONDecodeError as e:
            print(f"JSON解析失败: {e}")
            return []

    def _parse_test_steps(self, steps_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """解析测试步骤"""
        steps = []
        for step_data in steps_data:
            step = {
                "step_number": step_data.get("step", 1),
                "action": step_data.get("action", ""),
                "expected_result": step_data.get("expected", "")
            }
            steps.append(step)
        return steps


class OptimizedGenerationStrategy(GenerationStrategy):
    """优化生成策略（多轮迭代优化）"""

    def __init__(self, validator: TestCaseValidator):
        self.validator = validator
        self.max_iterations = 3

    def generate(
        self,
        requirement: Requirement,
        analysis: RequirementAnalysis,
        adapter: BaseAIAdapter,
        domain: Optional[str] = None
    ) -> List[TestCase]:
        """使用优化策略生成测试用例"""
        test_cases = []

        for iteration in range(self.max_iterations):
            # 第一次生成
            if iteration == 0:
                requirement_info = self._build_requirement_info(requirement, analysis)
                base_prompt = get_prompt_template(
                    PromptType.TEST_CASE_GENERATION,
                    requirement_info=requirement_info
                )
                domain_prompt = get_domain_prompt(domain) if domain else ""
                final_prompt = combine_prompts(base_prompt, domain_prompt)
            else:
                # 后续迭代进行优化
                existing_cases = "\n".join([f"- {case.title}" for case in test_cases])
                optimization_prompt = get_prompt_template(
                    PromptType.TEST_CASE_OPTIMIZATION,
                    test_cases=existing_cases
                )
                final_prompt = optimization_prompt

            # 调用AI模型
            response = adapter.chat(final_prompt)
            new_cases = self._parse_test_cases(response, requirement)

            # 验证并过滤
            for case in new_cases:
                validation_result = self.validator.validate(case)
                if validation_result.is_valid and case not in test_cases:
                    test_cases.append(case)

            # 如果已生成足够用例，提前结束
            if len(test_cases) >= 10:
                break

        return test_cases

    def _build_requirement_info(self, requirement: Requirement, analysis: RequirementAnalysis) -> str:
        """构建需求信息字符串"""
        info = f"""
需求ID: {requirement.id}
需求标题: {requirement.title}
需求描述: {requirement.description}

需求分析结果:
- 需求概述: {analysis.summary}
- 功能点: {', '.join(analysis.features)}
- 业务规则: {', '.join(analysis.business_rules)}
- 前置条件: {', '.join(analysis.preconditions)}
- 后置条件: {', '.join(analysis.postconditions)}
- 异常场景: {', '.join(analysis.exception_scenarios)}
- 测试关注点: {', '.join(analysis.test_focus_areas)}
"""
        return info

    def _parse_test_cases(self, response: str, requirement: Requirement) -> List[TestCase]:
        """解析AI响应为测试用例对象"""
        import json

        try:
            data = json.loads(response)
            test_cases_data = data.get("test_cases", [])

            test_cases = []
            for idx, case_data in enumerate(test_cases_data, 1):
                test_case = TestCase(
                    case_id=case_data.get("case_id", f"TC{idx:03d}"),
                    title=case_data.get("title", ""),
                    priority=case_data.get("priority", "P1"),
                    preconditions=case_data.get("preconditions", []),
                    test_steps=self._parse_test_steps(case_data.get("test_steps", [])),
                    postconditions=case_data.get("postconditions", []),
                    requirement_id=requirement.id,
                    requirement_title=requirement.title,
                    tags=case_data.get("tags", [])
                )
                test_cases.append(test_case)

            return test_cases
        except json.JSONDecodeError as e:
            print(f"JSON解析失败: {e}")
            return []

    def _parse_test_steps(self, steps_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """解析测试步骤"""
        steps = []
        for step_data in steps_data:
            step = {
                "step_number": step_data.get("step", 1),
                "action": step_data.get("action", ""),
                "expected_result": step_data.get("expected", "")
            }
            steps.append(step)
        return steps


class TestCaseGenerator:
    """测试用例生成器（策略模式）"""

    def __init__(
        self,
        adapter: BaseAIAdapter,
        validator: Optional[TestCaseValidator] = None,
        cost_tracker: Optional[CostTracker] = None
    ):
        """
        初始化生成器

        Args:
            adapter: AI模型适配器
            validator: 测试用例验证器
            cost_tracker: 成本追踪器
        """
        self.adapter = adapter
        self.validator = validator or TestCaseValidator()
        self.cost_tracker = cost_tracker or CostTracker()

        # 注册策略
        self.strategies: Dict[str, GenerationStrategy] = {
            "standard": StandardGenerationStrategy(self.validator),
            "optimized": OptimizedGenerationStrategy(self.validator)
        }

    def generate(
        self,
        requirement: Requirement,
        analysis: RequirementAnalysis,
        strategy: str = "standard",
        domain: Optional[str] = None
    ) -> TestCaseGenerationResult:
        """
        生成测试用例

        Args:
            requirement: 需求对象
            analysis: 需求分析结果
            strategy: 生成策略
            domain: 业务域

        Returns:
            测试用例生成结果
        """
        # 获取策略
        generation_strategy = self.strategies.get(strategy)
        if not generation_strategy:
            raise ValueError(f"不支持的生成策略: {strategy}")

        # 开始追踪
        generation_id = f"GEN-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}"
        start_time = time.time()

        # 生成测试用例
        test_cases = generation_strategy.generate(requirement, analysis, self.adapter, domain)

        # 计算生成时间
        generation_time = time.time() - start_time

        # 统计用例类型
        normal_cases = sum(1 for case in test_cases if case.priority in ["P0", "P1"])
        exception_cases = sum(1 for case in test_cases if "异常" in case.title or "错误" in case.title)
        boundary_cases = sum(1 for case in test_cases if "边界" in case.title or "极限" in case.title)

        # 获取成本信息
        cost_info = self.cost_tracker.get_current_cost()

        # 构建结果
        result = TestCaseGenerationResult(
            generation_id=generation_id,
            requirement_id=requirement.id,
            test_cases=test_cases,
            total_count=len(test_cases),
            normal_cases=normal_cases,
            exception_cases=exception_cases,
            boundary_cases=boundary_cases,
            tokens_used=cost_info["total_tokens"],
            cost=cost_info["total_cost"],
            model_used=self.adapter.model_name,
            generation_time=generation_time
        )

        return result

    def register_strategy(self, name: str, strategy: GenerationStrategy):
        """注册新的生成策略"""
        self.strategies[name] = strategy

    def get_available_strategies(self) -> List[str]:
        """获取可用的生成策略列表"""
        return list(self.strategies.keys())
