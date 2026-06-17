"""
智能推荐服务
支持：条件筛选 + 自然语言搜索 + AI意图解析
"""
import json
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_
from app.models.vehicle import Vehicle
from app.services.model_client import model_client

BRAND_MAP = {
    "bmw": "宝马",
    "mercedes": "奔驰", "mercedes-benz": "奔驰", "benz": "奔驰",
    "audi": "奥迪",
    "volkswagen": "大众", "vw": "大众",
    "toyota": "丰田",
    "honda": "本田",
    "nissan": "日产",
    "ford": "福特",
    "chevrolet": "雪佛兰",
    "hyundai": "现代",
    "kia": "起亚",
    "porsche": "保时捷",
    "land rover": "路虎",
    "jaguar": "捷豹",
    "volvo": "沃尔沃",
    "lexus": "雷克萨斯",
    "cadillac": "凯迪拉克",
    "buick": "别克",
    "mazda": "马自达",
    "subaru": "斯巴鲁",
    "peugeot": "标致",
    "citroen": "雪铁龙",
    "renault": "雷诺",
    "fiat": "菲亚特",
    "jeep": "吉普",
    "tesla": "特斯拉",
    "byd": "比亚迪",
    "geely": "吉利",
    "chery": "奇瑞",
    "great wall": "长城",
}

def normalize_brand(brand: str) -> str:
    """品牌名标准化：英文→中文"""
    if not brand:
        return "未知"
    lower = brand.lower().strip()
    return BRAND_MAP.get(lower, brand)


# AI意图解析提示词
INTENT_PARSE_PROMPT = """你是一个购车需求分析专家。根据用户的自然语言描述，提取购车筛选条件。

## 用户描述
{user_input}

## 支持的筛选字段
- brand: 品牌（如"宝马"、"奔驰"、"奥迪"）
- model: 车型（如"1系"、"C级"、"A4L"）
- color: 颜色（如"白色"、"黑色"、"红色"）
- min_year: 最少年份（如2015）
- max_price: 最高价格（单位：元，如50000表示5万）
- min_price: 最低价格（单位：元）
- max_mileage: 最大里程（单位：公里）
- condition_grade: 车况等级（A/B/C/D）
- keywords: 用户提到的其他关键词

## 规则
1. 如果用户没说某个条件，对应字段设为null
2. "预算X万" → max_price = X * 10000
3. "X年以后的" → min_year = X
4. 价格单位始终是元

请以JSON格式返回：
{{
  "brand": "品牌或null",
  "model": "车型或null", 
  "color": "颜色或null",
  "min_year": null,
  "max_price": null,
  "min_price": null,
  "max_mileage": null,
  "condition_grade": "A/B/C/D或null",
  "keywords": ["关键词列表"],
  "search_summary": "一句话总结用户需求"
}}

只返回JSON。"""


def parse_user_intent(user_input: str) -> dict:
    """
    AI解析用户自然语言搜索意图
    
    参数:
        user_input: 用户输入的自然语言
    
    返回:
        结构化的筛选条件
    """
    try:
        result_str = model_client.chat(
            messages=user_input,
            system_prompt=INTENT_PARSE_PROMPT,
            json_mode=True,
        )
        
        # 容错解析
        clean = result_str.strip()
        if clean.startswith("```"):
            lines = clean.split("\n")
            clean = "\n".join(lines[1:]) if len(lines) > 1 else clean
            if clean.endswith("```"):
                clean = clean[:-3]
        
        return json.loads(clean.strip())
        
    except Exception as e:
        print(f"[推荐] AI意图解析失败: {e}")
        # 降级：直接用原始输入做关键词匹配
        return {
            "brand": None, "model": None, "color": None,
            "min_year": None, "max_price": None, "min_price": None,
            "max_mileage": None, "condition_grade": None,
            "keywords": [user_input],
            "search_summary": f"用户搜索: {user_input}"
        }


def search_vehicles(
    db: Session,
    brand: Optional[str] = None,
    model: Optional[str] = None,
    color: Optional[str] = None,
    min_year: Optional[int] = None,
    max_year: Optional[int] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    max_mileage: Optional[int] = None,
    condition_grade: Optional[str] = None,
    review_status: str = "approved",  # 只搜已审核通过的
    limit: int = 20,
    offset: int = 0,
) -> List[Dict[str, Any]]:
    """
    条件筛选车辆（支持所有字段组合）
    
    参数:
        db: 数据库会话
        brand: 品牌
        model: 车型
        color: 颜色
        min_year: 最少年份
        max_year: 最多年份
        min_price: 最低价格
        max_price: 最高价格
        max_mileage: 最大里程
        condition_grade: 车况等级
        review_status: 审核状态
        limit: 返回条数
        offset: 偏移量
    
    返回:
        匹配的车辆列表
    """
    query = db.query(Vehicle)
    
    # 只查已审核通过的车辆
    if review_status:
        query = query.filter(Vehicle.review_status == review_status)
    
    # 动态构建筛选条件
    if brand:
        # 中文→英文反向映射
        REVERSE_BRAND_MAP = {v: k for k, v in BRAND_MAP.items()}
        english_brand = REVERSE_BRAND_MAP.get(brand, brand)
        query = query.filter(
            or_(
                Vehicle.brand.ilike(f"%{brand}%"),
                Vehicle.brand.ilike(f"%{english_brand}%")
            )
        )
    
    if model:
        query = query.filter(Vehicle.model.ilike(f"%{model}%"))
    
    if color:
        query = query.filter(Vehicle.external_color.ilike(f"%{color}%"))
    
    if min_year:
        query = query.filter(Vehicle.year >= min_year)
    
    if max_year:
        query = query.filter(Vehicle.year <= max_year)
    
    if min_price is not None:
        # 优先用最终定价，没有则用AI估价
        query = query.filter(
            or_(
                Vehicle.final_valuation >= min_price,
                and_(
                    Vehicle.final_valuation.is_(None),
                    Vehicle.ai_valuation >= min_price
                )
            )
        )
    
    if max_price is not None:
        query = query.filter(
            or_(
                Vehicle.final_valuation <= max_price,
                and_(
                    Vehicle.final_valuation.is_(None),
                    Vehicle.ai_valuation <= max_price
                )
            )
        )
    
    if max_mileage:
        query = query.filter(Vehicle.mileage <= max_mileage)
    
    if condition_grade:
        query = query.filter(
            or_(
                Vehicle.final_condition_grade == condition_grade.upper(),
                and_(
                    Vehicle.final_condition_grade.is_(None),
                    Vehicle.ai_condition_grade == condition_grade.upper()
                )
            )
        )
    
    # 总数
    total = query.count()
    
    # 分页 + 排序（最新上架在前）
    vehicles = query.order_by(Vehicle.created_at.desc()).offset(offset).limit(limit).all()
    
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "vehicles": [_vehicle_to_dict(v) for v in vehicles]
    }


def natural_language_search(
    db: Session,
    user_input: str,
    limit: int = 20,
) -> Dict[str, Any]:
    """
    自然语言搜索车辆
    
    参数:
        db: 数据库会话
        user_input: 用户自然语言描述
        limit: 返回条数
    
    返回:
        匹配的车辆列表 + AI解析的意图
    """
    # 第1步：AI解析意图
    intent = parse_user_intent(user_input)
    
    # 第2步：条件筛选
    results = search_vehicles(
        db=db,
        brand=intent.get("brand"),
        model=intent.get("model"),
        color=intent.get("color"),
        min_year=intent.get("min_year"),
        min_price=intent.get("min_price"),
        max_price=intent.get("max_price"),
        max_mileage=intent.get("max_mileage"),
        condition_grade=intent.get("condition_grade"),
        limit=limit,
    )
    
    # 第3步：如果精确匹配结果太少，尝试放宽条件
    if results["total"] == 0 and intent.get("brand"):
        # 去掉车型限制，只按品牌搜索
        results = search_vehicles(
            db=db,
            brand=intent.get("brand"),
            max_price=intent.get("max_price"),
            condition_grade=intent.get("condition_grade"),
            limit=limit,
        )
        intent["search_note"] = "精确匹配无结果，已放宽条件"
    
    return {
        "intent": intent,
        **results
    }


def get_similar_vehicles(
    db: Session,
    vehicle_id: str,
    limit: int = 5,
) -> List[Dict[str, Any]]:
    """
    获取相似车辆推荐
    
    基于同品牌、同价位区间的车辆
    
    参数:
        db: 数据库会话
        vehicle_id: 当前车辆ID
        limit: 返回条数
    
    返回:
        相似车辆列表
    """
    current = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not current:
        return []
    
    price = current.final_valuation or current.ai_valuation or 0
    price_low = price * 0.7
    price_high = price * 1.3
    
    query = db.query(Vehicle).filter(
        Vehicle.id != vehicle_id,
        Vehicle.review_status == "approved",
    )
    
    # 同品牌优先
    if current.brand:
        query = query.filter(Vehicle.brand.ilike(f"%{current.brand}%"))
    
    # 价格区间
    query = query.filter(
        or_(
            Vehicle.final_valuation.between(price_low, price_high),
            and_(
                Vehicle.final_valuation.is_(None),
                Vehicle.ai_valuation.between(price_low, price_high)
            )
        )
    )
    
    vehicles = query.limit(limit).all()
    return [_vehicle_to_dict(v) for v in vehicles]


def _vehicle_to_dict(vehicle: Vehicle) -> dict:
    """车辆ORM对象转字典"""
    return {
        "id": vehicle.id,
        "vin": vehicle.vin,
        "brand": vehicle.brand,
        "model": vehicle.model,
        "year": vehicle.year,
        "color": vehicle.external_color,
        "mileage": vehicle.mileage,
        "showcase_images": json.loads(vehicle.showcase_images) if vehicle.showcase_images else [],
        # "showcase_image_url": vehicle.showcase_image_url or "",
        "ai_valuation": vehicle.ai_valuation,
        "final_valuation": vehicle.final_valuation,
        "ai_condition_grade": vehicle.ai_condition_grade,
        "final_condition_grade": vehicle.final_condition_grade,
        "review_status": vehicle.review_status,
        "created_at": str(vehicle.created_at) if vehicle.created_at else None,
    }