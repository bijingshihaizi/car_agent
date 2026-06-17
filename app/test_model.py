"""测试模型客户端是否正常工作"""
from app.services.model_client import model_client
from app.core.config import settings

print("=" * 50)
print("测试模型配置")
print("=" * 50)

# 显示当前使用的模型
text_cfg = settings.get_text_model()
vision_cfg = settings.get_vision_model()

print(f"文本模型: {text_cfg.model_name} @ {text_cfg.api_base}")
print(f"视觉模型: {vision_cfg.model_name} @ {vision_cfg.api_base}")

print("\n" + "=" * 50)
print("测试文本对话...")
print("=" * 50)

try:
    response = model_client.chat("你好，请用一句话介绍你自己")
    print(f"✅ 成功: {response}")
except Exception as e:
    print(f"❌ 失败: {e}")

print("\n" + "=" * 50)
print("测试图片分析...")
print("=" * 50)

try:
    # 用一张公开的测试图片
    response = model_client.analyze_image(
        prompt="这张图片里有什么？用一句话回答",
        image_url="https://www.google.com/images/branding/googlelogo/2x/googlelogo_color_272x92dp.png"
    )
    print(f"✅ 成功: {response[:200]}...")
except Exception as e:
    print(f"❌ 失败: {e}")