"""
测试LangGraph图是否能正常运行
"""
from app.agents.graph import build_graph
from app.agents.state import CarDealerState

# 创建图（使用内存Checkpointer）
graph = build_graph()

# 模拟初始输入
initial_state: CarDealerState = {
    "task_id": "test-001",
    "session_id": "test-session-001",
    "vin": "WBA3A5C5XDF123456",
    "media_files": [
        {"file_url": "https://example.com/car_photo_1.jpg", "media_type": "image"},
        {"file_url": "https://example.com/car_video.mp4", "media_type": "video"},
        {"file_url": "https://example.com/engine_sound.wav", "media_type": "audio"},
    ],
    "current_step": "init",
    "next_action": "continue"
}

# 配置（thread_id用于会话追踪）
config = {"configurable": {"thread_id": "test-run-001"}}

# 运行图
print("=" * 50)
print("开始运行LangGraph工作流...")
print("=" * 50)

# 第一次调用，会一直运行到 human_review 节点前暂停
# （因为我们还没有设置 interrupt_before，所以会直接跑完）
result = graph.invoke(initial_state, config)

print("\n" + "=" * 50)
print("工作流执行完成！")
print("=" * 50)
print(f"最终状态:")
print(f"  车况等级: {result.get('condition_grade')}")
print(f"  AI估价: {result.get('ai_valuation')}")
print(f"  当前步骤: {result.get('current_step')}")
print(f"  审核状态: {result.get('review_status')}")
print(f"  下一步: {result.get('next_action')}")