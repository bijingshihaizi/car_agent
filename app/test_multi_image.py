"""
测试：多图综合分析（正面/侧面/尾部/内饰/损伤特写）
含完整闭环：评估 → 审核 → 展台图生成 → 标记已审核
"""
import json
import base64
from io import BytesIO
from PIL import Image

from app.agents.graph import build_graph
from app.agents.state import CarDealerState


def load_and_compress(image_path: str) -> str:
    """加载并压缩图片，返回base64"""
    img = Image.open(image_path)
    if img.width > 800:
        ratio = 800 / img.width
        img = img.resize((800, int(img.height * ratio)), Image.LANCZOS)
    buffer = BytesIO()
    img.convert("RGB").save(buffer, format="JPEG", quality=70)
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


# ===== 准备多张图片 =====
image_files = {
    "正面": "test_fbmw.jpg",
    "左侧": "test_lbmw.jpg",
    "右侧": "test_rbmw.jpg",
}

print("=" * 60)
print("加载多角度图片...")
print("=" * 60)

media_files = []
for angle, path in image_files.items():
    try:
        b64 = load_and_compress(path)
        media_files.append({
            "file_url": "",
            "media_type": "image",
            "image_base64": b64,
            "angle": angle
        })
        print(f"  ✅ {angle}: {path} ({len(b64)/1024:.1f} KB)")
    except FileNotFoundError:
        print(f"  ⚠️ {angle}: {path} 未找到，跳过")

print(f"\n共加载 {len(media_files)} 张图片")

# ===== 启动评估 =====
print("\n" + "=" * 60)
print("第1步：多图分析 + AI评估...")
print("=" * 60)

graph = build_graph()
thread_id = "multi-img-002"
config = {"configurable": {"thread_id": thread_id}}

initial_state: CarDealerState = {
    "task_id": "multi-img-002",
    "session_id": thread_id,
    "vin": "WBA1A31070E123456",
    "media_files": media_files,
    "current_step": "init",
    "next_action": "continue"
}

result = graph.invoke(initial_state, config)

print(f"\n📋 AI评估结果:")
print(f"   品牌: {result.get('car_brand')}")
print(f"   车型: {result.get('car_model')}")
print(f"   车况: {result.get('condition_grade')}")
print(f"   估价: {result.get('ai_valuation')} 元")
print(f"   依据: {result.get('valuation_reason')}")

ai_report = result.get('ai_report', {})
if ai_report:
    print(f"\n📄 AI评估报告:")
    print(f"   市场对比: {ai_report.get('market_comparison', '无')}")
    key_factors = ai_report.get('key_factors', [])
    if key_factors:
        print(f"   关键因素:")
        for f in key_factors:
            icon = "👍" if f.get('impact') == 'positive' else "👎"
            print(f"     {icon} {f.get('factor')}: {f.get('description')}")

# 确认暂停在审核节点
snapshot = graph.get_state(config)
print(f"\n⏸  流程暂停在: {snapshot.next}")

# ===== 审核通过 + 生成展台图 =====
print("\n" + "=" * 60)
print("第2步：审核通过 → 生成展台图...")
print("=" * 60)

graph.update_state(config, {
    "review_status": "approved",
    "review_comment": "评估合理，同意上架",
    "final_valuation": result.get("ai_valuation"),
    "final_condition_grade": result.get("condition_grade"),
    "next_action": "continue"
})

result = graph.invoke(None, config)

print(f"\n🎨 展台效果图:")
showcase_images = result.get("showcase_images", [])
if showcase_images:
    for i, img in enumerate(showcase_images, 1):
        print(f"   {i}. {img.get('angle', '未知角度')}: {img.get('url', '')[:80]}...")
else:
    print("   (无)")

# ===== 标记为已审核 =====
print("\n" + "=" * 60)
print("第3步：标记车辆为已审核（可搜索）...")
print("=" * 60)

from app.core.database import SessionLocal
from app.models.vehicle import Vehicle

db = SessionLocal()
v = db.query(Vehicle).filter(Vehicle.vin == "WBA1A31070E123456").first()
if v:
    v.review_status = "approved"
    v.brand = result.get("car_brand", "宝马")
    v.model = result.get("car_model", "1系")
    v.final_valuation = result.get("final_valuation")
    v.final_condition_grade = result.get("final_condition_grade")
    db.commit()
    print(f"✅ 已标记: {v.brand} {v.model} | {v.final_valuation}元 | 可搜索")
else:
    print("⚠️ 未找到车辆记录")
db.close()

# ===== 统计 =====
from app.services.model_client import model_client
stats = model_client.get_stats()
print(f"\n📊 消耗: {stats['total_tokens']} tokens | "
      f"调用{stats['total_calls']}次 | 费用¥{stats['total_cost_rmb']}")

print("\n" + "=" * 60)
print("完整闭环测试完成！现在可以搜索了：")
print('  curl -X POST http://localhost:8000/search/natural -H "Content-Type: application/json" -d \'{"query":"宝马1系"}\'')
print("=" * 60)