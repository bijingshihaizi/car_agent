"""
完整测试：本地图片 → AI分析 → AI评估 → 人在回路审核
"""
import json
import base64
from io import BytesIO
from PIL import Image

from app.agents.graph import build_graph
from app.agents.state import CarDealerState

# ===== 1. 准备图片 =====
image_path = "test_bmw.jpg"
print(f"加载图片: {image_path}")

img = Image.open(image_path)
if img.width > 800:
    ratio = 800 / img.width
    img = img.resize((800, int(img.height * ratio)), Image.LANCZOS)

buffer = BytesIO()
img.convert("RGB").save(buffer, format="JPEG", quality=70)
image_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
print(f"图片已压缩: {len(image_base64)/1024:.1f} KB")

# ===== 2. 启动Graph评估 =====
print("\n" + "=" * 60)
print("启动完整评估流程...")
print("=" * 60)

graph = build_graph()

initial_state: CarDealerState = {
    "task_id": "bmw-eval-001",
    "session_id": "bmw-eval-001",
    "vin": "WBA1A31070E123456",
    "media_files": [
        {
            "file_url": "", 
            "media_type": "image",
            "image_base64": image_base64  # 直接传base64
        }
    ],
    "current_step": "init",
    "next_action": "continue"
}

config = {"configurable": {"thread_id": "bmw-eval-001"}}

# 第一次运行：自动停在 human_review 前
print("\n▶ 第1步：AI分析图片 + 评估...")
result = graph.invoke(initial_state, config)

print(f"\n📋 AI评估结果:")
print(f"   品牌: {result.get('car_brand')}")
print(f"   车型: {result.get('car_model')}")
print(f"   车况: {result.get('condition_grade')}")
print(f"   估价: {result.get('ai_valuation')} 元")
print(f"   依据: {result.get('valuation_reason')}")

# 查看是否暂停在审核节点
snapshot = graph.get_state(config)
print(f"\n⏸  流程暂停在: {snapshot.next}")
print(f"   (应该是 'human_review')")

# ===== 3. 模拟人工审核 =====
print("\n" + "=" * 60)
print("▶ 第2步：人工审核（模拟通过）...")
print("=" * 60)

graph.update_state(config, {
    "review_status": "approved",
    "review_comment": "评估准确，同意上架",
    "final_valuation": result.get("ai_valuation"),
    "final_condition_grade": result.get("condition_grade"),
    "next_action": "continue"
})

result = graph.invoke(None, config)

print(f"\n✅ 审核通过，流程继续")
print(f"   最终定价: {result.get('final_valuation')} 元")
print(f"   最终车况: {result.get('final_condition_grade')}")
print(f"   当前步骤: {result.get('current_step')}")

snapshot = graph.get_state(config)
print(f"   流程状态: {'已完成 ✅' if snapshot.next is None else '进行中'}")

print("\n" + "=" * 60)
print("完整评估流程测试完成！")
print("=" * 60)