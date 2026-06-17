"""
测试本地图片分析（压缩后发送）
"""
import json
import base64
from io import BytesIO
from PIL import Image
from app.services.model_client import model_client

image_path = "test_bmw.jpg"

print("=" * 60)
print(f"测试本地图片: {image_path}")
print("=" * 60)

try:
    # 读取、压缩图片
    img = Image.open(image_path)
    print(f"原始尺寸: {img.size}")
    
    # 缩小到最大宽度800px
    max_width = 800
    if img.width > max_width:
        ratio = max_width / img.width
        new_size = (max_width, int(img.height * ratio))
        img = img.resize(new_size, Image.LANCZOS)
        print(f"压缩后尺寸: {img.size}")
    
    # 转JPEG（压缩质量）
    buffer = BytesIO()
    img.convert("RGB").save(buffer, format="JPEG", quality=70)
    image_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
    print(f"压缩后大小: {len(image_base64) / 1024:.1f} KB")
    
    # 发送分析
    print("\n发送给AI分析...")
    result = model_client.analyze_image(
        prompt="请描述这张图片中的汽车。品牌？颜色？外观如何？",
        image_base64=image_base64,
        json_mode=False,  # 先不用JSON，看能不能返回内容
    )
    
    print(f"\n✅ AI回复:\n{result}")
    
except FileNotFoundError:
    print(f"❌ 找不到图片: {image_path}")
except ImportError:
    print("❌ 缺少Pillow库，请先安装: pip install Pillow")
except Exception as e:
    import traceback
    print(f"❌ 错误: {e}")
    traceback.print_exc()