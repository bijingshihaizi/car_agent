"""
二手车系统 - 内部管理后台 (Gradio)
使用者：管理员、审核师、销售
"""
import gradio as gr
from app.core.database import SessionLocal
from app.models.vehicle import Vehicle
from app.models.appointment import Appointment
from app.services.model_client import model_client


def get_pending_vehicles():
    db = SessionLocal()
    vehicles = db.query(Vehicle).filter(
        Vehicle.review_status == "pending_ai_review"
    ).all()
    db.close()
    return [
        (f"{v.vin} | {v.brand or '未知'} {v.model or ''} | ¥{v.ai_valuation or 0}", v.id)
        for v in vehicles
    ]


def load_review_detail(vehicle_id):
    if not vehicle_id:
        return "", "", "", "", []
    db = SessionLocal()
    v = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    db.close()
    if not v:
        return "", "", "", "", []

    import json
    report = json.loads(v.ai_report) if v.ai_report else {}
    images = json.loads(v.showcase_images) if v.showcase_images else []
    image_urls = [img["url"] for img in images] if images else []

    return (
        f"{v.brand or '未知'} {v.model or ''}",
        f"{v.ai_valuation or 0} 元",
        v.ai_condition_grade or "-",
        report.get("summary", "暂无"),
        image_urls
    )


def approve_vehicle(vehicle_id, comment):
    if not vehicle_id:
        return "请先选择车辆", gr.update()
    from app.agents.graph import graph_app
    thread_id = f"eval-{vehicle_id}"
    config = {"configurable": {"thread_id": thread_id}}
    try:
        graph_app.update_state(config, {
            "review_status": "approved",
            "review_comment": comment or "审核通过",
            "final_valuation": 0,
            "final_condition_grade": "",
            "next_action": "continue"
        })
        graph_app.invoke(None, config)

        db = SessionLocal()
        v = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
        if v:
            v.review_status = "approved"
            db.commit()
        db.close()
        return "✅ 审核通过", gr.update(choices=get_pending_vehicles())
    except Exception as e:
        return f"❌ 错误: {e}", gr.update()


def reject_vehicle(vehicle_id, comment):
    if not vehicle_id:
        return "请先选择车辆", gr.update()
    from app.agents.graph import graph_app
    thread_id = f"eval-{vehicle_id}"
    config = {"configurable": {"thread_id": thread_id}}
    try:
        graph_app.update_state(config, {
            "review_status": "rejected",
            "review_comment": comment or "驳回修改",
            "next_action": "wait_review"
        })
        graph_app.invoke(None, config)

        db = SessionLocal()
        v = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
        if v:
            v.review_status = "rejected"
            db.commit()
        db.close()
        return "❌ 已驳回", gr.update(choices=get_pending_vehicles())
    except Exception as e:
        return f"❌ 错误: {e}", gr.update()


def build_review_tab():
    gr.Markdown("## 🚗 车辆评估审核台")

    vehicle_list = gr.Dropdown(
        label="待审核车辆",
        choices=get_pending_vehicles(),
        interactive=True
    )
    refresh_btn = gr.Button("刷新列表")

    gr.Markdown("---")
    gr.Markdown("### 审核详情")

    with gr.Row():
        with gr.Column(scale=1):
            detail_brand = gr.Textbox(label="品牌/车型", interactive=False)
            detail_price = gr.Textbox(label="AI估价", interactive=False)
            detail_grade = gr.Textbox(label="车况等级", interactive=False)
        with gr.Column(scale=2):
            detail_summary = gr.Textbox(label="评估依据", lines=4, interactive=False)

    detail_images = gr.Gallery(label="展台效果图", columns=3)
    comment = gr.Textbox(label="审核意见", placeholder="驳回时请填写原因")

    with gr.Row():
        approve_btn = gr.Button("✅ 通过", variant="primary")
        reject_btn = gr.Button("❌ 驳回", variant="stop")

    result_msg = gr.Textbox(label="操作结果", interactive=False)

    refresh_btn.click(
        fn=lambda: gr.update(choices=get_pending_vehicles()),
        outputs=vehicle_list
    )
    vehicle_list.change(
        fn=load_review_detail,
        inputs=vehicle_list,
        outputs=[detail_brand, detail_price, detail_grade, detail_summary, detail_images]
    )
    approve_btn.click(
        fn=approve_vehicle,
        inputs=[vehicle_list, comment],
        outputs=[result_msg, vehicle_list]
    )
    reject_btn.click(
        fn=reject_vehicle,
        inputs=[vehicle_list, comment],
        outputs=[result_msg, vehicle_list]
    )


def get_all_vehicles():
    db = SessionLocal()
    vehicles = db.query(Vehicle).order_by(Vehicle.created_at.desc()).limit(50).all()
    db.close()
    return [
        [v.vin, v.brand or "-", v.model or "-",
         f"{v.final_valuation or v.ai_valuation or 0} 元",
         v.final_condition_grade or v.ai_condition_grade or "-",
         v.review_status or "-"]
        for v in vehicles
    ]


def build_vehicles_tab():
    gr.Markdown("## 🚙 车辆列表")
    refresh_btn = gr.Button("刷新")
    table = gr.Dataframe(
        headers=["VIN", "品牌", "车型", "价格", "车况", "状态"],
        value=get_all_vehicles(),
        interactive=False
    )
    refresh_btn.click(fn=get_all_vehicles, outputs=table)


def get_appointments():
    db = SessionLocal()
    appts = db.query(Appointment).order_by(Appointment.appointment_time.desc()).limit(50).all()
    data = []
    for a in appts:
        vehicle = db.query(Vehicle).filter(Vehicle.id == a.vehicle_id).first() if hasattr(a, 'vehicle_id') else None
        data.append([
            a.id[:8] + "...",
            a.customer_name,
            f"{vehicle.brand} {vehicle.model}" if vehicle else "-",
            str(a.appointment_time) if a.appointment_time else "-",
            a.status or "-"
        ])
    db.close()
    return data


def build_appointments_tab():
    gr.Markdown("## 📅 预约管理")
    refresh_btn = gr.Button("刷新")
    table = gr.Dataframe(
        headers=["ID", "客户", "车辆", "时间", "状态"],
        value=get_appointments(),
        interactive=False
    )
    refresh_btn.click(fn=get_appointments, outputs=table)


def get_stats():
    stats = model_client.get_stats()
    return (
        stats["total_calls"],
        stats["total_tokens"],
        stats["total_cost_rmb"],
    )


def build_stats_tab():
    gr.Markdown("## 📊 LLM 调用统计")
    refresh_btn = gr.Button("刷新")
    with gr.Row():
        calls = gr.Number(label="总调用次数")
        tokens = gr.Number(label="总 Token 消耗")
        cost = gr.Number(label="总费用 (¥)")
    refresh_btn.click(
        fn=get_stats,
        outputs=[calls, tokens, cost]
    )


def create_admin_ui():
    with gr.Blocks(title="二手车管理后台") as demo:
        gr.Markdown("# 🚗 二手车 AI 智能评估系统 - 管理后台")
        with gr.Tab("🚗 审核台"):
            build_review_tab()
        with gr.Tab("🚙 车辆管理"):
            build_vehicles_tab()
        with gr.Tab("📅 预约管理"):
            build_appointments_tab()
        with gr.Tab("📊 统计"):
            build_stats_tab()
    return demo


demo = create_admin_ui()
demo.launch(server_port=7860)