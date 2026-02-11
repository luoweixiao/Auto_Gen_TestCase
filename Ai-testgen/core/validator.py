"""
测试用例质量校验器
确保生成的测试用例符合质量标准
"""
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from models.test_case import TestCase, TestCaseStep


@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    score: float  # 质量分数 0-100

    def __post_init__(self):
        if self.is_valid and not self.errors:
            self.errors = []
        if not self.warnings:
            self.warnings = []


class TestCaseValidator:
    """测试用例验证器"""

    def __init__(self):
        # 验证规则配置
        self.rules = {
            "min_steps": 1,  # 最少步骤数
            "max_steps": 20,  # 最多步骤数
            "min_title_length": 5,  # 标题最小长度
            "max_title_length": 200,  # 标题最大长度
            "required_fields": ["case_id", "title", "priority", "test_steps"],  # 必填字段
            "valid_priorities": ["P0", "P1", "P2", "P3"],  # 有效优先级
        }

    def validate(self, test_case: TestCase) -> ValidationResult:
        """
        验证测试用例

        Args:
            test_case: 测试用例对象

        Returns:
            验证结果
        """
        errors = []
        warnings = []
        score = 100.0

        # 1. 验证必填字段
        errors.extend(self._validate_required_fields(test_case))

        # 2. 验证标题
        title_errors, title_warnings = self._validate_title(test_case.title)
        errors.extend(title_errors)
        warnings.extend(title_warnings)

        # 3. 验证优先级
        priority_errors = self._validate_priority(test_case.priority)
        errors.extend(priority_errors)

        # 4. 验证测试步骤
        step_errors, step_warnings = self._validate_test_steps(test_case.test_steps)
        errors.extend(step_errors)
        warnings.extend(step_warnings)

        # 5. 验证前置条件
        precondition_warnings = self._validate_preconditions(test_case.preconditions)
        warnings.extend(precondition_warnings)

        # 6. 验证测试数据
        test_data_warnings = self._validate_test_data(test_case.test_data)
        warnings.extend(test_data_warnings)

        # 7. 计算质量分数
        score = self._calculate_score(errors, warnings, test_case)

        # 判断是否有效
        is_valid = len(errors) == 0

        return ValidationResult(
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            score=score
        )

    def _validate_required_fields(self, test_case: TestCase) -> List[str]:
        """验证必填字段"""
        errors = []

        for field in self.rules["required_fields"]:
            if not hasattr(test_case, field):
                errors.append(f"缺少必填字段: {field}")
            else:
                value = getattr(test_case, field)
                if value is None or (isinstance(value, (list, dict)) and not value):
                    errors.append(f"必填字段 {field} 不能为空")

        return errors

    def _validate_title(self, title: str) -> tuple[List[str], List[str]]:
        """验证标题"""
        errors = []
        warnings = []

        if not title:
            errors.append("测试用例标题不能为空")
            return errors, warnings

        if len(title) < self.rules["min_title_length"]:
            errors.append(f"标题长度不能少于 {self.rules['min_title_length']} 个字符")

        if len(title) > self.rules["max_title_length"]:
            warnings.append(f"标题长度超过 {self.rules['max_title_length']} 个字符，建议精简")

        # 检查标题描述性
        if len(title.split()) < 3:
            warnings.append("标题描述过于简单，建议增加更多细节")

        return errors, warnings

    def _validate_priority(self, priority: str) -> List[str]:
        """验证优先级"""
        errors = []

        if priority not in self.rules["valid_priorities"]:
            errors.append(f"无效的优先级: {priority}，有效值为: {', '.join(self.rules['valid_priorities'])}")

        return errors

    def _validate_test_steps(self, test_steps: List[Dict[str, Any]]) -> tuple[List[str], List[str]]:
        """验证测试步骤"""
        errors = []
        warnings = []

        if not test_steps:
            errors.append("测试用例必须包含至少一个测试步骤")
            return errors, warnings

        if len(test_steps) < self.rules["min_steps"]:
            errors.append(f"测试步骤数量不能少于 {self.rules['min_steps']} 个")

        if len(test_steps) > self.rules["max_steps"]:
            warnings.append(f"测试步骤数量超过 {self.rules['max_steps']} 个，建议拆分测试用例")

        # 验证每个步骤
        for idx, step in enumerate(test_steps, 1):
            step_errors, step_warnings = self._validate_single_step(step, idx)
            errors.extend(step_errors)
            warnings.extend(step_warnings)

        # 检查步骤序号连续性
        step_numbers = [step.get("step_number", 0) for step in test_steps]
        if step_numbers != sorted(step_numbers):
            warnings.append("测试步骤序号不连续或未按顺序排列")

        return errors, warnings

    def _validate_single_step(self, step: Dict[str, Any], step_number: int) -> tuple[List[str], List[str]]:
        """验证单个测试步骤"""
        errors = []
        warnings = []

        # 验证步骤序号
        if "step_number" not in step:
            errors.append(f"步骤 {step_number} 缺少 step_number 字段")

        # 验证操作描述
        action = step.get("action", "")
        if not action:
            errors.append(f"步骤 {step_number} 的操作描述不能为空")
        elif len(action) < 3:
            warnings.append(f"步骤 {step_number} 的操作描述过于简单")

        # 验证预期结果
        expected = step.get("expected_result", "")
        if not expected:
            errors.append(f"步骤 {step_number} 的预期结果不能为空")
        elif len(expected) < 3:
            warnings.append(f"步骤 {step_number} 的预期结果过于简单")

        return errors, warnings

    def _validate_preconditions(self, preconditions: List[str]) -> List[str]:
        """验证前置条件"""
        warnings = []

        if not preconditions:
            warnings.append("测试用例未设置前置条件，建议补充")

        return warnings

    def _validate_test_data(self, test_data: Dict[str, Any]) -> List[str]:
        """验证测试数据"""
        warnings = []

        if not test_data:
            warnings.append("测试用例未设置测试数据，建议补充")

        return warnings

    def _calculate_score(self, errors: List[str], warnings: List[str], test_case: TestCase) -> float:
        """
        计算质量分数

        Args:
            errors: 错误列表
            warnings: 警告列表
            test_case: 测试用例

        Returns:
            质量分数 0-100
        """
        score = 100.0

        # 错误扣分（每个错误扣20分）
        score -= len(errors) * 20

        # 警告扣分（每个警告扣5分）
        score -= len(warnings) * 5

        # 加分项
        # 有前置条件
        if test_case.preconditions:
            score += 2

        # 有测试数据
        if test_case.test_data:
            score += 2

        # 有后置条件
        if test_case.postconditions:
            score += 2

        # 有标签
        if test_case.tags:
            score += 1

        # 步骤数量合理（3-10个步骤）
        if 3 <= len(test_case.test_steps) <= 10:
            score += 3

        # 确保分数在0-100之间
        score = max(0.0, min(100.0, score))

        return round(score, 2)


class TestCaseBatchValidator:
    """批量测试用例验证器"""

    def __init__(self):
        self.validator = TestCaseValidator()

    def validate_batch(self, test_cases: List[TestCase]) -> Dict[str, Any]:
        """
        批量验证测试用例

        Args:
            test_cases: 测试用例列表

        Returns:
            批量验证结果
        """
        results = []
        valid_count = 0
        invalid_count = 0
        total_score = 0.0

        for test_case in test_cases:
            result = self.validator.validate(test_case)
            results.append({
                "case_id": test_case.case_id,
                "is_valid": result.is_valid,
                "score": result.score,
                "errors": result.errors,
                "warnings": result.warnings
            })

            if result.is_valid:
                valid_count += 1
            else:
                invalid_count += 1

            total_score += result.score

        avg_score = total_score / len(test_cases) if test_cases else 0.0

        return {
            "total_count": len(test_cases),
            "valid_count": valid_count,
            "invalid_count": invalid_count,
            "valid_rate": valid_count / len(test_cases) if test_cases else 0.0,
            "average_score": round(avg_score, 2),
            "results": results
        }
