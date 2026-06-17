"""
填充测试数据脚本
向数据库插入多种品牌/车型/价位的车辆，用于测试搜索和推荐功能
"""
import uuid
import random
from datetime import datetime, timedelta
from app.core.database import SessionLocal
from app.models.vehicle import Vehicle
from sqlalchemy import func

# ============================================================
# 测试数据定义
# ============================================================

TEST_VEHICLES = [
    # ─── 宝马 ───
    {"vin": "TEST-BMW-001", "brand": "宝马", "model": "1系 118i", "year": 2010, "external_color": "白色", "mileage": 80000, "ai_valuation": 31000, "final_valuation": 30000, "ai_condition_grade": "C", "final_condition_grade": "C", "review_status": "approved"},
    {"vin": "TEST-BMW-002", "brand": "宝马", "model": "1系 120i", "year": 2012, "external_color": "白色", "mileage": 65000, "ai_valuation": 48000, "final_valuation": 46000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-BMW-003", "brand": "宝马", "model": "3系 320i", "year": 2015, "external_color": "白色", "mileage": 55000, "ai_valuation": 88000, "final_valuation": 85000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-BMW-004", "brand": "宝马", "model": "3系 320Li", "year": 2016, "external_color": "黑色", "mileage": 48000, "ai_valuation": 102000, "final_valuation": 98000, "ai_condition_grade": "A", "final_condition_grade": "A", "review_status": "approved"},
    {"vin": "TEST-BMW-005", "brand": "宝马", "model": "5系 525Li", "year": 2014, "external_color": "黑色", "mileage": 72000, "ai_valuation": 145000, "final_valuation": 140000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-BMW-006", "brand": "宝马", "model": "X1 sDrive18i", "year": 2013, "external_color": "白色", "mileage": 68000, "ai_valuation": 62000, "final_valuation": 60000, "ai_condition_grade": "C", "final_condition_grade": "C", "review_status": "approved"},
    {"vin": "TEST-BMW-007", "brand": "宝马", "model": "X3 xDrive28i", "year": 2015, "external_color": "棕色", "mileage": 58000, "ai_valuation": 125000, "final_valuation": 120000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    
    # ─── 奔驰 ───
    {"vin": "TEST-BENZ-001", "brand": "奔驰", "model": "C200 CGI", "year": 2012, "external_color": "黑色", "mileage": 78000, "ai_valuation": 55000, "final_valuation": 53000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-BENZ-002", "brand": "奔驰", "model": "C200 L", "year": 2016, "external_color": "白色", "mileage": 42000, "ai_valuation": 115000, "final_valuation": 110000, "ai_condition_grade": "A", "final_condition_grade": "A", "review_status": "approved"},
    {"vin": "TEST-BENZ-003", "brand": "奔驰", "model": "E200 L", "year": 2015, "external_color": "黑色", "mileage": 55000, "ai_valuation": 155000, "final_valuation": 150000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-BENZ-004", "brand": "奔驰", "model": "GLC 260", "year": 2017, "external_color": "白色", "mileage": 38000, "ai_valuation": 185000, "final_valuation": 180000, "ai_condition_grade": "A", "final_condition_grade": "A", "review_status": "approved"},
    {"vin": "TEST-BENZ-005", "brand": "奔驰", "model": "A200", "year": 2014, "external_color": "红色", "mileage": 62000, "ai_valuation": 68000, "final_valuation": 65000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    
    # ─── 奥迪 ───
    {"vin": "TEST-AUDI-001", "brand": "奥迪", "model": "A4L 2.0T", "year": 2011, "external_color": "白色", "mileage": 90000, "ai_valuation": 50000, "final_valuation": 48000, "ai_condition_grade": "C", "final_condition_grade": "C", "review_status": "approved"},
    {"vin": "TEST-AUDI-002", "brand": "奥迪", "model": "A4L 35TFSI", "year": 2016, "external_color": "白色", "mileage": 45000, "ai_valuation": 98000, "final_valuation": 95000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-AUDI-003", "brand": "奥迪", "model": "A6L 30FSI", "year": 2014, "external_color": "黑色", "mileage": 62000, "ai_valuation": 135000, "final_valuation": 130000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-AUDI-004", "brand": "奥迪", "model": "Q5 40TFSI", "year": 2015, "external_color": "白色", "mileage": 55000, "ai_valuation": 128000, "final_valuation": 125000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-AUDI-005", "brand": "奥迪", "model": "Q3 35TFSI", "year": 2017, "external_color": "橙色", "mileage": 32000, "ai_valuation": 108000, "final_valuation": 105000, "ai_condition_grade": "A", "final_condition_grade": "A", "review_status": "approved"},
    
    # ─── 大众 ───
    {"vin": "TEST-VW-001", "brand": "大众", "model": "高尔夫 1.4T", "year": 2014, "external_color": "白色", "mileage": 60000, "ai_valuation": 52000, "final_valuation": 50000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-VW-002", "brand": "大众", "model": "迈腾 2.0T", "year": 2015, "external_color": "黑色", "mileage": 58000, "ai_valuation": 78000, "final_valuation": 75000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-VW-003", "brand": "大众", "model": "帕萨特 1.8T", "year": 2016, "external_color": "黑色", "mileage": 50000, "ai_valuation": 82000, "final_valuation": 80000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-VW-004", "brand": "大众", "model": "途观 1.8T", "year": 2013, "external_color": "白色", "mileage": 75000, "ai_valuation": 55000, "final_valuation": 52000, "ai_condition_grade": "C", "final_condition_grade": "C", "review_status": "approved"},
    {"vin": "TEST-VW-005", "brand": "大众", "model": "速腾 1.4T", "year": 2017, "external_color": "白色", "mileage": 35000, "ai_valuation": 72000, "final_valuation": 70000, "ai_condition_grade": "A", "final_condition_grade": "A", "review_status": "approved"},
    
    # ─── 丰田 ───
    {"vin": "TEST-TOY-001", "brand": "丰田", "model": "卡罗拉 1.8L", "year": 2014, "external_color": "白色", "mileage": 65000, "ai_valuation": 42000, "final_valuation": 40000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-TOY-002", "brand": "丰田", "model": "凯美瑞 2.0G", "year": 2015, "external_color": "黑色", "mileage": 55000, "ai_valuation": 72000, "final_valuation": 70000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-TOY-003", "brand": "丰田", "model": "汉兰达 2.0T", "year": 2016, "external_color": "白色", "mileage": 48000, "ai_valuation": 128000, "final_valuation": 125000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-TOY-004", "brand": "丰田", "model": "RAV4 2.0L", "year": 2017, "external_color": "白色", "mileage": 38000, "ai_valuation": 92000, "final_valuation": 90000, "ai_condition_grade": "A", "final_condition_grade": "A", "review_status": "approved"},
    
    # ─── 本田 ───
    {"vin": "TEST-HON-001", "brand": "本田", "model": "思域 1.5T", "year": 2016, "external_color": "白色", "mileage": 45000, "ai_valuation": 68000, "final_valuation": 65000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-HON-002", "brand": "本田", "model": "雅阁 2.0L", "year": 2015, "external_color": "黑色", "mileage": 52000, "ai_valuation": 78000, "final_valuation": 75000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-HON-003", "brand": "本田", "model": "CR-V 2.4L", "year": 2014, "external_color": "白色", "mileage": 62000, "ai_valuation": 72000, "final_valuation": 70000, "ai_condition_grade": "B", "final_condition_grade": "B", "review_status": "approved"},
    {"vin": "TEST-HON-004", "brand": "本田", "model": "飞度 1.5L", "year": 2013, "external_color": "蓝色", "mileage": 70000, "ai_valuation": 28000, "final_valuation": 26000, "ai_condition_grade": "C", "final_condition_grade": "C", "review_status": "approved"},
    
    # ─── 几辆待审核的（测试搜索不会返回它们） ───
    {"vin": "TEST-PENDING-001", "brand": "宝马", "model": "7系 730Li", "year": 2012, "external_color": "黑色", "mileage": 85000, "ai_valuation": 180000, "final_valuation": None, "ai_condition_grade": "B", "final_condition_grade": None, "review_status": "pending_ai_review"},
    {"vin": "TEST-PENDING-002", "brand": "奔驰", "model": "S400 L", "year": 2014, "external_color": "黑色", "mileage": 68000, "ai_valuation": 250000, "final_valuation": None, "ai_condition_grade": "A", "final_condition_grade": None, "review_status": "pending_ai_review"},
]

# ============================================================
# 执行填充
# ============================================================

def seed_data():
    db = SessionLocal()
    
    existing_count = db.query(Vehicle).filter(Vehicle.vin.like("TEST-%")).count()
    
    if existing_count > 0:
        print(f"⚠️ 数据库中已有 {existing_count} 辆测试车")
        choice = input("是否清空测试数据并重新填充？(y/n): ")
        if choice.lower() == 'y':
            db.query(Vehicle).filter(Vehicle.vin.like("TEST-%")).delete()
            db.commit()
            print("✅ 已清空旧测试数据")
        else:
            print("❌ 取消操作")
            db.close()
            return
    
    inserted = 0
    skipped = 0
    
    for data in TEST_VEHICLES:
        existing = db.query(Vehicle).filter(Vehicle.vin == data["vin"]).first()
        if existing:
            skipped += 1
            continue
        
        vehicle = Vehicle(
            id=str(uuid.uuid4()),
            vin=data["vin"],
            brand=data["brand"],
            model=data["model"],
            year=data["year"],
            external_color=data["external_color"],
            mileage=data["mileage"],
            ai_valuation=data["ai_valuation"],
            final_valuation=data["final_valuation"],
            ai_condition_grade=data["ai_condition_grade"],
            final_condition_grade=data["final_condition_grade"],
            review_status=data["review_status"],
            created_at=datetime.utcnow() - timedelta(days=random.randint(0, 60)),
            updated_at=datetime.utcnow(),
        )
        db.add(vehicle)
        inserted += 1
    
    db.commit()
    db.close()
    
    # 统计
    db2 = SessionLocal()
    total = db2.query(Vehicle).count()
    approved = db2.query(Vehicle).filter(Vehicle.review_status == "approved").count()
    pending = db2.query(Vehicle).filter(Vehicle.review_status.like("pending%")).count()
    
    brands = db2.query(Vehicle.brand, func.count(Vehicle.id)).filter(
        Vehicle.review_status == "approved"
    ).group_by(Vehicle.brand).all()
    
    db2.close()
    
    print("\n" + "=" * 50)
    print("📊 数据填充完成")
    print("=" * 50)
    print(f"  新增: {inserted} 辆")
    print(f"  跳过(已存在): {skipped} 辆")
    print(f"  数据库总计: {total} 辆")
    print(f"  已审核可搜索: {approved} 辆")
    print(f"  待审核(不可搜索): {pending} 辆")
    print(f"\n  各品牌数量:")
    for brand, count in brands:
        print(f"    {brand}: {count} 辆")
    print("=" * 50)
    
    # 价格统计
    db3 = SessionLocal()
    result = db3.query(
        func.avg(Vehicle.final_valuation),
        func.min(Vehicle.final_valuation),
        func.max(Vehicle.final_valuation),
    ).filter(Vehicle.review_status == "approved", Vehicle.final_valuation > 0).first()
    db3.close()
    
    if result[0]:
        print(f"\n  价格区间: {result[1]/10000:.1f}万 ~ {result[2]/10000:.1f}万")
        print(f"  均价: {result[0]/10000:.1f}万")


if __name__ == "__main__":
    seed_data()