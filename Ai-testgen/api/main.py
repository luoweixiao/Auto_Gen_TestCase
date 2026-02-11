"""
AI TestGen API 主应用

FastAPI 应用主入口，提供测试用例生成相关的RESTful API。
"""

import uvicorn
import sys
import os

# Add the project root directory to Python path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

from adapters import QwenAdapter, QianfanAdapter, DoubaoAdapter, GlmAdapter
from core.generator import TestCaseGenerator
from models.requirement import Requirement, RequirementAnalysis
from models.test_case import TestCase, TestCaseGenerationResult
from config.settings import settings
from utils.logger import get_logger

# 初始化日志
logger = get_logger(__name__)

# 创建FastAPI应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI驱动的智能测试用例生成系统",
    docs_url="/docs",
    redoc_url="/redoc"
)

# 配置CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 在生产环境中应该设置具体的域名
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 模型配置
def get_ai_adapter(model: str = "qwen"):
    """
    获取AI模型适配器
    
    Args:
        model: 模型名称 (qwen, qianfan, doubao)
        
    Returns:
        AI模型适配器实例
    """
    if model == "qwen" and settings.QWEN_API_KEY:
        return QwenAdapter(
            api_key=settings.QWEN_API_KEY,
            model_name=settings.QWEN_MODEL,
            api_url=settings.QWEN_API_URL
        )
    elif model == "qianfan" and settings.QIANFAN_API_KEY:
        return QianfanAdapter(
            api_key=settings.QIANFAN_API_KEY,
            secret_key=settings.QIANFAN_SECRET_KEY,
            model_name=settings.QIANFAN_MODEL
        )
    elif model == "doubao" and settings.DOBAO_API_KEY:
        return DoubaoAdapter(
            api_key=settings.DOBAO_API_KEY,
            model_name=settings.DOBAO_MODEL,
            api_url=settings.DOBAO_API_URL
        )
    elif model == "glm" and settings.GLM_API_KEY:
        return GlmAdapter(
            api_key=settings.GLM_API_KEY,
            model_name=settings.GLM_MODEL,
            api_url=settings.GLM_API_URL
        )
    else:
        raise HTTPException(
            status_code=400,
            detail=f"未配置有效的{model}模型API密钥"
        )

# 请求模型
class GenerateTestCaseRequest(BaseModel):
    """生成测试用例请求模型"""
    requirement_text: str = Field(..., description="需求文本")
    test_type: str = Field(default="functional", description="测试类型")
    priority: str = Field(default="high", description="优先级")
    strategy: str = Field(default="standard", description="生成策略")
    domain: Optional[str] = Field(default=None, description="业务域")
    model: str = Field(default="qwen", description="使用的AI模型 (qwen, qianfan, doubao, glm)")

class BatchGenerateTestCaseRequest(BaseModel):
    """批量生成测试用例请求模型"""
    requirements: List[str] = Field(..., description="需求文本列表")
    test_type: str = Field(default="functional", description="测试类型")
    priority: str = Field(default="high", description="优先级")
    strategy: str = Field(default="standard", description="生成策略")
    domain: Optional[str] = Field(default=None, description="业务域")
    model: str = Field(default="qwen", description="使用的AI模型 (qwen, qianfan, doubao, glm)")

# 响应模型
class TestCaseResponse(BaseModel):
    """测试用例响应模型"""
    case_id: str
    title: str
    priority: str
    preconditions: List[str]
    test_steps: List[Dict[str, Any]]
    postconditions: List[str]
    requirement_id: str
    requirement_title: str
    tags: List[str]

    class Config:
        """配置"""
        from_attributes = True

class GenerateTestCaseResponse(BaseModel):
    """生成测试用例响应模型"""
    generation_id: str
    requirement_id: str
    test_cases: List[TestCaseResponse]
    total_count: int
    normal_cases: int
    exception_cases: int
    boundary_cases: int
    tokens_used: int
    cost: float
    model_used: str
    generation_time: float

# API端点
@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "Welcome to AI TestGen API",
        "version": settings.APP_VERSION,
        "docs": "/docs"
    }

@app.post("/api/v1/test-cases/generate", response_model=GenerateTestCaseResponse)
async def generate_test_cases(
    request: GenerateTestCaseRequest,
    adapter: Any = Depends(lambda: get_ai_adapter(request.model))
):
    """
    生成测试用例
    
    根据需求文本生成测试用例，支持多种生成策略和业务域。
    """
    try:
        # 创建需求对象
        requirement = Requirement(
            id=f"REQ-{hash(request.requirement_text) % 10000:04d}",
            title=request.requirement_text[:50] + "..." if len(request.requirement_text) > 50 else request.requirement_text,
            description=request.requirement_text,
            priority=request.priority,
            test_type=request.test_type
        )
        
        # 创建需求分析结果（简化版）
        analysis = RequirementAnalysis(
            summary=request.requirement_text,
            features=[request.requirement_text],
            business_rules=[],
            preconditions=[],
            postconditions=[],
            exception_scenarios=[],
            test_focus_areas=[]
        )
        
        # 创建生成器
        generator = TestCaseGenerator(adapter=adapter)
        
        # 生成测试用例
        result = generator.generate(
            requirement=requirement,
            analysis=analysis,
            strategy=request.strategy,
            domain=request.domain
        )
        
        # 转换为响应模型
        test_cases_response = [
            TestCaseResponse.model_validate(case) for case in result.test_cases
        ]
        
        return GenerateTestCaseResponse(
            generation_id=result.generation_id,
            requirement_id=result.requirement_id,
            test_cases=test_cases_response,
            total_count=result.total_count,
            normal_cases=result.normal_cases,
            exception_cases=result.exception_cases,
            boundary_cases=result.boundary_cases,
            tokens_used=result.tokens_used,
            cost=result.cost,
            model_used=result.model_used,
            generation_time=result.generation_time
        )
        
    except Exception as e:
        logger.error(f"生成测试用例失败: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"生成测试用例失败: {str(e)}"
        )

@app.post("/api/v1/test-cases/batch-generate")
async def batch_generate_test_cases(
    request: BatchGenerateTestCaseRequest,
    adapter: Any = Depends(lambda: get_ai_adapter(request.model))
):
    """
    批量生成测试用例
    
    根据多个需求文本批量生成测试用例。
    """
    results = []
    
    for req_text in request.requirements:
        try:
            # 创建需求对象
            requirement = Requirement(
                id=f"REQ-{hash(req_text) % 10000:04d}",
                title=req_text[:50] + "..." if len(req_text) > 50 else req_text,
                description=req_text,
                priority=request.priority,
                test_type=request.test_type
            )
            
            # 创建需求分析结果（简化版）
            analysis = RequirementAnalysis(
                summary=req_text,
                features=[req_text],
                business_rules=[],
                preconditions=[],
                postconditions=[],
                exception_scenarios=[],
                test_focus_areas=[]
            )
            
            # 创建生成器
            generator = TestCaseGenerator(adapter=adapter)
            
            # 生成测试用例
            result = generator.generate(
                requirement=requirement,
                analysis=analysis,
                strategy=request.strategy,
                domain=request.domain
            )
            
            results.append({
                "requirement": req_text,
                "test_cases": [
                    TestCaseResponse.model_validate(case) for case in result.test_cases
                ],
                "total_count": result.total_count
            })
            
        except Exception as e:
            results.append({
                "requirement": req_text,
                "error": f"生成失败: {str(e)}"
            })
    
    return {"results": results}

# 启动应用
if __name__ == "__main__":
    uvicorn.run(
        "api.main:app",
        host=settings.API_HOST,
        port=settings.API_PORT,
        reload=True
    )
