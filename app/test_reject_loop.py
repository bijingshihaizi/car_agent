"""
测试：驳回 → AI重新评估 → 再次审核 完整闭环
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

# ===== 2. 构建图 =====
graph = build_graph()
thread_id = "bmw-reject-test-001"
config = {"configurable": {"thread_id": thread_id}}

# ===== 3. 第一次评估 =====
print("\n" + "=" * 60)
print("第1轮：AI评估")
print("=" * 60)

initial_state: CarDealerState = {
    "task_id": "bmw-reject-001",
    "session_id": thread_id,
    "vin": "WBA1A31070E123456",
    "media_files": [{
        "file_url": "",
        "media_type": "image",
        "image_base64": image_base64
    }],
    "current_step": "init",
    "next_action": "continue"
}

result = graph.invoke(initial_state, config)

print(f"\n📋 第1次评估:")
print(f"   品牌: {result.get('car_brand')}")
print(f"   车型: {result.get('car_model')}")
print(f"   车况: {result.get('condition_grade')}")
print(f"   估价: {result.get('ai_valuation')} 元")
print(f"   依据: {result.get('valuation_reason')}")

# 确认暂停
snapshot = graph.get_state(config)
print(f"\n⏸  暂停在: {snapshot.next}")

# ===== 4. 模拟驳回 =====
print("\n" + "=" * 60)
print("第2轮：审核驳回（模拟评估师发现新问题）")
print("=" * 60)

reject_feedback = """驳回。请重新评估：
1. 前保险杠损伤比照片看起来更严重，应该是 moderate 而非 minor
2. 右后轮毂有明显剐蹭，之前遗漏了
3. 这台车有过一次过户记录，影响价格
请降低车况等级并重新估价。"""

print(f"审核意见: {reject_feedback}")

graph.update_state(config, {
    "review_status": "rejected",
    "review_comment": reject_feedback,
    "next_action": "wait_review"
})

# 恢复执行 → 回到 ai_evaluation_node 重新评估
result = graph.invoke(None, config)

print(f"\n📋 第2次评估（被驳回后）:")
print(f"   车况: {result.get('condition_grade')}")
print(f"   估价: {result.get('ai_valuation')} 元")
print(f"   依据: {result.get('valuation_reason')}")

# 确认再次暂停
snapshot = graph.get_state(config)
print(f"\n⏸  再次暂停在: {snapshot.next}")

# ===== 5. 模拟审核通过 =====
print("\n" + "=" * 60)
print("第3轮：审核通过")
print("=" * 60)

graph.update_state(config, {
    "review_status": "approved",
    "review_comment": "修正后评估合理，同意上架",
    "final_valuation": result.get("ai_valuation"),
    "final_condition_grade": result.get("condition_grade"),
    "next_action": "continue"
})

result = graph.invoke(None, config)

print(f"\n✅ 最终结果:")
print(f"   最终定价: {result.get('final_valuation')} 元")
print(f"   最终车况: {result.get('final_condition_grade')}")
print(f"   当前步骤: {result.get('current_step')}")

snapshot = graph.get_state(config)
print(f"   流程状态: {'已完成 ✅' if snapshot.next is None else '进行中'}")

# ===== 6. 对比 =====
print("\n" + "=" * 60)
print("总结：两轮评估对比")
print("=" * 60)
print(f"  第1次 → 第2次（驳回修正后）")
print(f"  流程: AI评估 → 审核驳回 → AI重新评估 → 审核通过 → 上架")

# 查网关统计
from app.services.model_client import model_client
stats = model_client.get_stats()
print(f"\n📊 本次总消耗: {stats['total_tokens']} tokens, "
      f"调用{stats['total_calls']}次, 费用¥{stats['total_cost_rmb']}")