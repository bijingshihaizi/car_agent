"""
完整测试：用户注册 → 销售排班 → 搜索 → 预约 → 销售确认 → 通知
前提：先删除 car_agent.db 并重启服务，且已有一辆审核通过的车辆（运行过 test_multi_image）
运行：python -m app.test_full_appointment
"""
import requests
import json
import time

BASE_URL = "http://localhost:8000"

def step(label, method, path, **kwargs):
    print(f"\n{'='*50}")
    print(f"▶ {label}")
    print(f"{method} {path}")
    if "json" in kwargs:
        print(f"Body: {json.dumps(kwargs['json'], ensure_ascii=False)}")
    if "headers" in kwargs:
        print(f"Headers: {kwargs['headers']}")
    res = requests.request(method, f"{BASE_URL}{path}", **kwargs)
    print(f"Status: {res.status_code}")
    if res.text:
        try:
            data = res.json()
            print(json.dumps(data, ensure_ascii=False, indent=2))
        except:
            print(res.text)
    else:
        print("(无响应体)")
    if res.status_code >= 400:
        print(f"❌ 错误，终止测试")
        exit(1)
    return res.json() if res.headers.get("content-type","").startswith("application/json") else res.text

def main():
    print("=" * 60)
    print("🚀 预约全链路测试")
    print("=" * 60)
    time.sleep(1)

    # 1. 注册管理员
    admin = step("注册管理员", "POST", "/auth/register", json={
        "email": "admin@test.com", "password": "123456", "role": "admin", "display_name": "管理员"
    })

    # 2. 注册销售1（张经理）
    zhang = step("注册销售1（张经理）", "POST", "/auth/register", json={
        "email": "zhang@test.com", "password": "123456", "role": "sales",
        "display_name": "张经理", "phone": "13900001111"
    })
    zhang_id = zhang["id"]

    # 3. 设置销售1档案
    step("设置张经理档案", "POST", "/auth/sales/profile", json={
        "user_id": zhang_id,
        "specialty_brands": "宝马,奔驰",
        "max_per_day": 3,
        "weight": 20,
        "work_schedule": {
            "monday": {"start": "09:00", "end": "18:00"},
            "tuesday": {"start": "09:00", "end": "18:00"},
            "wednesday": {"start": "09:00", "end": "18:00"},
            "thursday": {"start": "09:00", "end": "18:00"},
            "friday": {"start": "09:00", "end": "18:00"}
        }
    })

    # 4. 注册销售2（李顾问）
    li = step("注册销售2（李顾问）", "POST", "/auth/register", json={
        "email": "li@test.com", "password": "123456", "role": "sales",
        "display_name": "李顾问", "phone": "13900002222"
    })
    li_id = li["id"]

    # 5. 设置销售2档案
    step("设置李顾问档案", "POST", "/auth/sales/profile", json={
        "user_id": li_id,
        "specialty_brands": "奥迪,大众",
        "max_per_day": 3,
        "weight": 15
    })

    # 6. 注册客户
    customer = step("注册客户（张三）", "POST", "/auth/register", json={
        "email": "zhangsan@test.com", "password": "123456", "role": "customer",
        "display_name": "张三", "phone": "13800138000"
    })
    customer_token = customer["token"]

    # 7. 搜索车辆
    print("\n🔍 搜索车辆...")
    search_res = requests.get(f"{BASE_URL}/search/vehicles", params={"brand": "宝马", "limit": 1})
    vehicles = search_res.json().get("vehicles", [])
    if not vehicles:
        print("❌ 没有已审核的车辆，请先运行 python -m app.test_multi_image")
        return
    vehicle = vehicles[0]
    vehicle_id = vehicle["id"]
    print(f"📌 选中车辆：{vehicle['brand']} {vehicle['model']} (ID: {vehicle_id})")

    # 8. 客户创建预约（携带Token）
    appointment_time = "2026-06-16T10:00:00"
    appointment = step("客户创建预约", "POST", "/appointments",
        headers={"Authorization": f"Bearer {customer_token}"},
        json={
            "vehicle_id": vehicle_id,
            "customer_name": "张三",
            "customer_phone": "13800138000",
            "appointment_time": appointment_time
        }
    )
    appointment_id = appointment["id"]
    assigned_sales = appointment.get("assigned_sales", {})
    print(f"✅ 预约已创建，分配销售：{assigned_sales.get('name')} (理由：{assigned_sales.get('reason')})")

    # 9. 销售登录
    sales_login = step("销售（张经理）登录", "POST", "/auth/login", json={
        "email": "zhang@test.com", "password": "123456"
    })
    sales_token = sales_login["token"]

    # 10. 销售确认预约
    confirm_res = step("销售确认预约", "PATCH", f"/appointments/{appointment_id}",
        headers={"Authorization": f"Bearer {sales_token}"},
        json={"status": "confirmed"}
    )
    message = confirm_res.get("message", "")
    if message:
        print(f"\n📩 通知消息:\n{message}")

    # 11. 查看预约详情（使用销售token）
    step("查看预约详情", "GET", f"/appointments/{appointment_id}",
        headers={"Authorization": f"Bearer {sales_token}"})

    # 12. 管理员登录查看全部预约
    admin_login = step("管理员登录", "POST", "/auth/login", json={
        "email": "admin@test.com", "password": "123456"
    })
    admin_token = admin_login["token"]
    step("管理员查看全部预约", "GET", "/appointments",
        headers={"Authorization": f"Bearer {admin_token}"})

    print("\n" + "=" * 60)
    print("✅ 全链路测试通过！")
    print("=" * 60)

if __name__ == "__main__":
    main()