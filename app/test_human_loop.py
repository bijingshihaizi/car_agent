"""
测试完整的人在回路流程（真实AI调用）
"""
import requests
import json

BASE_URL = "http://localhost:8000"

print("=" * 60)
print("测试：二手车AI评估 - 真实AI调用")
print("=" * 60)

# 使用免费的公开车辆图片进行测试
test_images = [
    # 一辆白车的公开图片
    "https://upload.wikimedia.org/wikipedia/commons/thumb/2/25/2018_Toyota_Camry_%28ASV70R%29_Ascent_sedan_%282018-10-01%29_01.jpg/640px-2018_Toyota_Camry_%28ASV70R%29_Ascent_sedan_%282018-10-01%29_01.jpg",
]

print("\n📤 第1步：启动评估任务（分析真实车辆图片）...")
eval_data = {
    "vin": "TEST-VIN-TOYOTA-001",
    "media_files": [
        {"file_url": url, "media_type": "image"} for url in test_images
    ]
}
response = requests.post(f"{BASE_URL}/evaluations/start", json=eval_data, timeout=120)
result = response.json()
print(json.dumps(result, indent=2, ensure_ascii=False))

thread_id = result["thread_id"]

# 第2步：查看状态
print(f"\n📊 第2步：查看评估状态...")
response = requests.get(f"{BASE_URL}/evaluations/{thread_id}/status")
status = response.json()
print(json.dumps(status, indent=2, ensure_ascii=False))

# 第3步：模拟人工审核 - 通过
print(f"\n✅ 第3步：人工审核【通过】...")
review_data = {
    "action": "approved",
    "comment": "AI评估合理，同意",
}
response = requests.post(
    f"{BASE_URL}/evaluations/{thread_id}/review", 
    json=review_data, 
    timeout=30
)
review_result = response.json()
print(json.dumps(review_result, indent=2, ensure_ascii=False))

print("\n" + "=" * 60)
print("真实AI调用测试完成！")
print("=" * 60)