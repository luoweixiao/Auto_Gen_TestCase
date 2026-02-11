"""
豆包大模型集成测试脚本

测试豆包大模型适配器的基本功能是否正常工作。
"""

import os
from adapters import DoubaoAdapter
from config.settings import settings


def test_doubao_adapter():
    """
    测试豆包大模型适配器
    """
    print("🧪 测试豆包大模型适配器...")
    print("=" * 50)
    
    # 检查API密钥配置
    if not settings.DOBAO_API_KEY:
        print("⚠️  警告: 未配置DOBAO_API_KEY，请在.env文件中配置")
        print("跳过豆包大模型集成测试")
        return False
    
    try:
        # 初始化适配器
        adapter = DoubaoAdapter(
            api_key=settings.DOBAO_API_KEY,
            model_name=settings.DOBAO_MODEL,
            api_url=settings.DOBAO_API_URL
        )
        print(f"✅ 豆包大模型适配器初始化成功")
        print(f"   模型: {adapter.model_name}")
        print(f"   API地址: {adapter.api_url}")
        
        # 测试单轮对话
        print("\n📝 测试单轮对话...")
        prompt = "你好，请简单介绍一下自己"
        response = adapter.chat(prompt)
        print(f"✅ 单轮对话测试成功")
        print(f"   响应内容: {response.content[:100]}...")
        print(f"   使用Token: {response.usage}")
        print(f"   延迟: {response.latency:.2f}秒")
        
        # 测试多轮对话
        print("\n🔄 测试多轮对话...")
        messages = [
            {"role": "user", "content": "你好，我是测试用户"},
            {"role": "assistant", "content": "你好，我是豆包大模型，很高兴为你服务！"},
            {"role": "user", "content": "请帮我生成一个简单的测试用例"}
        ]
        multi_response = adapter.chat_with_messages(messages)
        print(f"✅ 多轮对话测试成功")
        print(f"   响应内容: {multi_response.content[:100]}...")
        print(f"   使用Token: {multi_response.usage}")
        
        # 测试成本计算
        print("\n💰 测试成本计算...")
        if response.usage:
            input_tokens = response.usage.get("prompt_tokens", 0)
            output_tokens = response.usage.get("completion_tokens", 0)
            cost = adapter.calculate_cost(input_tokens, output_tokens)
            print(f"✅ 成本计算测试成功")
            print(f"   输入Token: {input_tokens}")
            print(f"   输出Token: {output_tokens}")
            print(f"   预估成本: {cost:.6f}元")
        
        # 测试支持的模型
        print("\n📋 测试支持的模型...")
        supported_models = adapter.get_supported_models()
        print(f"✅ 支持的模型列表:")
        for model in supported_models:
            print(f"   - {model}")
        
        print("\n" + "=" * 50)
        print("🎉 豆包大模型集成测试全部通过！")
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        print("\n" + "=" * 50)
        print("⚠️  豆包大模型集成测试失败，请检查配置和网络连接")
        return False


def test_model_selection():
    """
    测试模型选择功能
    """
    print("\n🧪 测试模型选择功能...")
    print("=" * 50)
    
    # 测试不同模型的配置
    models = [
        ("qwen", "通义千问"),
        ("qianfan", "百度千帆"),
        ("doubao", "豆包大模型")
    ]
    
    for model_key, model_name in models:
        api_key_attr = f"{model_key.upper()}_API_KEY"
        api_key = getattr(settings, api_key_attr, None)
        
        if api_key:
            print(f"✅ {model_name} API密钥已配置")
        else:
            print(f"⚠️  {model_name} API密钥未配置")
    
    print("\n" + "=" * 50)
    print("✅ 模型选择功能测试完成！")


if __name__ == "__main__":
    print("🚀 AI TestGen 集成测试")
    print("=" * 50)
    
    # 测试豆包大模型适配器
    doubao_test_result = test_doubao_adapter()
    
    # 测试模型选择功能
    test_model_selection()
    
    print("\n" + "=" * 50)
    print("📋 测试总结:")
    print(f"豆包大模型集成测试: {'通过' if doubao_test_result else '失败'}")
    print("\n提示:")
    print("1. 请确保在.env文件中正确配置了API密钥")
    print("2. 请确保网络连接正常")
    print("3. 可以通过 http://localhost:8000/docs 访问API文档")
