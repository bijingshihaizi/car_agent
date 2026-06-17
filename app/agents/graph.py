"""
LangGraph 核心编排图
节点已接入真实AI模型调用
"""
import json
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.sqlite import SqliteSaver
import sqlite3

from app.agents.state import CarDealerState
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


# ============================================================
# 提示词模板（Prompt Engineering）
# ============================================================

MEDIA_ANALYSIS_PROMPT = """你是一个专业的二手车检测专家。请仔细分析这张车辆照片，提取以下信息：

1. **车辆外观**：车身颜色、整体成色、是否有可见损伤（划痕、凹陷、锈蚀等）
2. **关键部件**：大灯、轮胎、轮毂、玻璃是否完好
3. **品牌型号识别**：如果能看出品牌和车型，请指出
4. **异常发现**：任何你认为需要特别关注的问题

请以JSON格式返回：
{
  "brand": "品牌名称或null",
  "model": "车型名称或null", 
  "color": "车身颜色",
  "overall_condition": "excellent/good/fair/poor",
  "damages": [
    {"part": "受损部位", "severity": "minor/moderate/severe", "description": "描述"}
  ],
  "notable_findings": ["值得注意的发现"],
  "summary": "一句话总结车况"
}

只返回JSON，不要包含任何其他内容。"""


EVALUATION_PROMPT = """你是一个资深的二手车评估师。根据以下车辆信息、市场行情和系统内相似车辆记录，给出专业的估价和车况评级。

## 车辆基本信息
- 车架号(VIN): {vin}
- 品牌: {brand}
- 车型: {model}
- 颜色: {color}

## 多角度检测报告
{findings}

## 市场行情
{market_context}

## 评估要求
1. **综合所有角度**进行分析，正面/侧面/尾部/内饰各有侧重
2. 车况评级：A（优秀）、B（良好）、C（一般）、D（较差）
3. 估价：**必须参考市场行情数据**，结合多角度检测结果给出合理估价
4. 如果某些角度缺失，在评估中注明
5. **参考系统内相似车辆记录**，确保估价与历史评估一致
6. 如果系统内有相同车型，估价偏差不应超过±15%

请以JSON格式返回：
{{
  "condition_grade": "A/B/C/D",
  "estimated_price": 数字（单位：元）,
  "price_range": {{
    "low": 最低合理价格,
    "high": 最高合理价格
  }},
  "key_factors": [
    {{"factor": "影响因素", "impact": "positive/negative", "description": "说明"}}
  ],
  "market_comparison": "与市场行情对比分析",
  "missing_angles": ["缺失的角度，如无可写'无'"],
  "maintenance_suggestions": ["保养建议"],
  "summary": "评估总结"
}}

只返回JSON。不要包含任何其他内容。"""

EVALUATION_REEVALUATE_PROMPT = """你是一个资深的二手车评估师。审核员驳回了你之前的评估。

**重要：审核员是资深专家，其意见具有最终权威。你必须基于审核员的意见修正评估，即使与你从照片中观察到的有差异，也以审核员意见为准。**

## 车辆基本信息
- 车架号(VIN): {vin}
- 品牌: {brand}
- 车型: {model}
- 颜色: {color}

## 检测发现（AI图片分析）
{findings}

## 市场行情
{market_context}

## ⚠️ 审核员驳回意见（以此为准！）
{review_comment}

## 评估要求
1. **以审核员意见为最高优先级**，修改车况评级和估价
2. 在 changes_from_previous 中明确说明根据审核意见做了哪些修改
3. 车况评级：A（优秀）、B（良好）、C（一般）、D（较差）

请以JSON格式返回：
{{
  "condition_grade": "A/B/C/D",
  "estimated_price": 数字（单位：元）,
  "price_range": {{
    "low": 最低合理价格,
    "high": 最高合理价格
  }},
  "key_factors": [
    {{"factor": "影响因素", "impact": "positive/negative", "description": "说明"}}
  ],
  "changes_from_previous": "说明本次相比上次做了哪些修正（必须提到审核员指出的问题）",
  "maintenance_suggestions": ["保养建议"],
  "summary": "评估总结"
}}

只返回JSON。不要包含任何其他内容。"""


SHOWCASE_IMAGE_PROMPT = """Transform this car photo into a professional dealership showcase image.
- Place the car on a clean, glossy showroom floor
- Use neutral white/grey studio background
- Add soft, even professional lighting
- Keep the car's original color, model, and proportions exactly the same
- Remove any shadows, dirt, or background clutter
- Make it look like a premium car dealership display photo
- Do NOT change the car itself, only the background and lighting"""



# ============================================================
# 节点函数（接入真实AI）
# ============================================================

def media_analysis_node(state: CarDealerState) -> dict:
    """
    多模态解析节点
    分析上传的车辆照片，提取外观、损伤、品牌等信息
    """
    media_files = state.get("media_files", [])
    print(f"[media_analysis] 开始解析 {len(media_files)} 个媒体文件")
    
    if not media_files:
        return {
            "visual_description": "无媒体文件",
            "current_step": "media_analysis_skipped",
            "next_action": "continue"
        }
    
    all_damages = []
    all_findings = []
    all_summaries = [] 
    brand = None
    model = None
    color = None
    overall = "fair"
    
    # 逐个分析图片
    for i, media in enumerate(media_files):
        file_url = media.get("file_url", "")
        image_base64 = media.get("image_base64", "")  # ← 新增
        media_type = media.get("media_type", "image")
        
        if media_type != "image":
            continue
    
        if not file_url and not image_base64:
            continue
        
        try:
            print(f"[media_analysis] 分析第 {i+1} 张图片")
            if image_base64:
                result_str = model_client.analyze_image(
                    prompt=MEDIA_ANALYSIS_PROMPT,
                    image_base64=image_base64,
                    json_mode=True,
                )
            else:
                print(f"[media_analysis] 分析第 {i+1} 张图片: {file_url}")
                result_str = model_client.analyze_image(
                    prompt=MEDIA_ANALYSIS_PROMPT,
                    image_url=file_url,
                    json_mode=True,
                )
            
            # 解析JSON结果
            print(f"[media_analysis] 原始返回: {repr(result_str[:300])}")
            # result = json.loads(result_str)
            
            # 容错解析
            clean_str = result_str.strip()
            # 去掉可能的 ```json ... ``` 包裹
            if clean_str.startswith("```"):
                lines = clean_str.split("\n")
                clean_str = "\n".join(lines[1:]) if len(lines) > 1 else clean_str
                if clean_str.endswith("```"):
                    clean_str = clean_str[:-3]
            clean_str = clean_str.strip()
            clean_str = clean_str.replace(",\n    ", ", ")

            try:
                result = json.loads(clean_str)
            except json.JSONDecodeError:
                # 尝试从返回中提取JSON片段
                import re
                json_match = re.search(r'\{.*\}', clean_str, re.DOTALL)
                if json_match:
                    try:
                        result = json.loads(json_match.group())
                    except:
                        result = None
                else:
                    result = None

            if result is None:
                print(f"[media_analysis] 无法解析JSON，使用默认值")
                result = {
                    "brand": "未知",
                    "model": "未知",
                    "color": "未知",
                    "overall_condition": "fair",
                    "damages": [],
                    "notable_findings": [f"AI返回非JSON格式: {result_str[:100]}"],
                    "summary": result_str[:200]
                }
            
            # 汇总信息
            if result.get("brand") and not brand:
                brand = result["brand"]
            if result.get("model") and not model:
                model = result["model"]
            if result.get("color") and not color:
                color = result["color"]
            
            all_damages.extend(result.get("damages", []))
            all_findings.extend(result.get("notable_findings", []))
            
            # 取最差的车况
            condition_order = {"excellent": 4, "good": 3, "fair": 2, "poor": 1}
            current = condition_order.get(result.get("overall_condition", "fair"), 2)
            if current < condition_order.get(overall, 2):
                overall = result.get("overall_condition", "fair")
            
            print(f"[media_analysis] 第 {i+1} 张分析完成: {result.get('summary', '')}")
            
        except json.JSONDecodeError as e:
            print(f"[media_analysis] JSON解析失败: {e}")
            all_findings.append(f"图片{i+1}解析结果格式异常")
        except Exception as e:
            print(f"[media_analysis] 图片{i+1}分析失败: {e}")
            all_findings.append(f"图片{i+1}分析失败: {str(e)}")
    
    # ===== 多图综合汇总 =====
    if len(media_files) > 1:
        print(f"[media_analysis] 多图综合汇总 ({len(media_files)} 张)...")
        
        # 去重损伤
        seen_parts = set()
        unique_damages = []
        for d in all_damages:
            part = d.get("part", "")
            if part not in seen_parts:
                seen_parts.add(part)
                unique_damages.append(d)
        
        # 构建综合描述
        visual_description = f"【多图综合评估】共分析{len(media_files)}张照片（"
        visual_description += "、".join([m.get("angle", "未知") for m in media_files])
        visual_description += f"）。\n整体车况: {overall}级。\n"
        
        if brand and model:
            visual_description += f"确认车型: {brand} {model}，{color}。\n"
        
        visual_description += "\n各角度摘要:\n"
        for s in all_summaries:
            visual_description += f"  {s}\n"
        
        if unique_damages:
            visual_description += f"\n损伤汇总（去重后共{len(unique_damages)}处）:\n"
            for d in unique_damages:
                visual_description += f"  - {d['part']} ({d['severity']}): {d['description']}\n"
        
        if all_findings:
            visual_description += f"\n其他发现:\n"
            for f in all_findings:
                visual_description += f"  - {f}\n"
    else:
        # 单图，保持原逻辑
        visual_description = f"车况评级: {overall}。"
        if all_damages:
            damage_desc = "；".join([f"{d['part']}: {d['description']}" for d in all_damages])
            visual_description += f" 发现损伤: {damage_desc}"
        if all_findings:
            visual_description += f" 其他发现: {'; '.join(all_findings)}"
    
    return {
        "car_brand": normalize_brand(brand) or "未知",
        "car_model": model or "未知",
        "color": color or "未知",
        "visual_description": visual_description,
        "current_step": "media_analysis_done",
        "next_action": "continue"
    }


def ai_evaluation_node(state: CarDealerState) -> dict:
    """
    AI评估节点
    基于多模态解析结果，综合评估车况等级和市场价格
    """
    from app.services.rag_service import rag_service
    from app.core.database import SessionLocal
    from app.models.vehicle import Vehicle
    from sqlalchemy import or_

    print(f"[ai_evaluation] 开始评估 VIN={state.get('vin', 'N/A')}")
    
    # 构建评估输入
    vin = state.get("vin", "未知")
    brand = state.get("car_brand", "待确认")
    model = state.get("car_model", "待确认")
    color = state.get("color", "未知")
    findings = state.get("visual_description", "无检测数据")

    # ===== RAG检索：查找相似车型历史成交价 =====
    print(f"[ai_evaluation] RAG检索: {brand} {model}")
    similar_records = rag_service.search_similar(
        brand=brand, 
        model=model, 
        top_k=5
    )
    market_context = rag_service.generate_market_context(similar_records)
    print(f"[ai_evaluation] 找到 {len(similar_records)} 条相似成交记录")

    # ===== 新增：数据库相似车辆检索 =====
    db_context = ""
    try:
        db = SessionLocal()
        # 检索同品牌+同车型的已审核车辆
        db_query = db.query(Vehicle).filter(
            Vehicle.review_status == "approved",
            Vehicle.id != state.get("vehicle_db_id", ""),  # 排除自己
        )
        
        if brand and brand != "未知":
            db_query = db_query.filter(Vehicle.brand.ilike(f"%{brand}%"))
        if model and model != "未知":
            db_query = db_query.filter(Vehicle.model.ilike(f"%{model}%"))
        
        db_vehicles = db_query.order_by(Vehicle.created_at.desc()).limit(5).all()
        
        if db_vehicles:
            db_context = "\n## 📋 系统内相似车辆记录（已审核通过）\n\n"
            prices = []
            for i, v in enumerate(db_vehicles, 1):
                price = v.final_valuation or v.ai_valuation or 0
                grade = v.final_condition_grade or v.ai_condition_grade or "?"
                prices.append(price)
                db_context += (
                    f"{i}. {v.brand} {v.model} {v.year}年 | "
                    f"{v.external_color} | {v.mileage}km | "
                    f"车况{grade}级 | "
                    f"**定价：{price/10000:.2f}万**\n"
                )
            
            avg = sum(prices) / len(prices)
            db_context += f"\n> 系统内共{len(db_vehicles)}辆相似车，均价约**{avg/10000:.1f}万元**\n"
            print(f"[ai_evaluation] 数据库找到 {len(db_vehicles)} 辆相似车，均价{avg/10000:.1f}万")
        else:
            print(f"[ai_evaluation] 数据库中暂无相似车辆")
            
        db.close()
    except Exception as e:
        print(f"[ai_evaluation] 数据库检索失败: {e}")
    
    # 合并市场行情
    full_market_context = market_context + "\n" + db_context

     # ===== 关键新增：检查是否有驳回意见 =====
    review_comment = state.get("review_comment", "")
    is_reevaluation = state.get("review_status") == "rejected"
    
    if is_reevaluation and review_comment:
        print(f"[ai_evaluation] ⚠️ 这是重新评估！审核意见: {review_comment[:100]}")
        prompt = EVALUATION_REEVALUATE_PROMPT.format(
            vin=vin,
            brand=brand,
            model=model,
            color=color,
            findings=findings,
            market_context=market_context,
            review_comment=review_comment
        )
    else:
        print(f"[ai_evaluation] 开始评估 VIN={vin}")
        prompt = EVALUATION_PROMPT.format(
            vin=vin,
            brand=brand,
            model=model,
            color=color,
            findings=findings,
            market_context=market_context
        )
    
    try:
        result_str = model_client.chat(
            messages=prompt,
            system_prompt="你是一个资深的二手车评估师，估值准确、客观、有依据。",
            json_mode=True,
        )
        
        result = json.loads(result_str)
        
        print(f"[ai_evaluation] 评估完成: 等级={result.get('condition_grade')}, "
              f"估价={result.get('estimated_price')}元")
        
        return {
            "condition_grade": result.get("condition_grade", "B"),
            "ai_valuation": result.get("estimated_price", 0),
            "valuation_reason": result.get("summary", ""),
            "ai_report": result,
            "current_step": "ai_evaluation_done",
            "review_status": "pending_ai_review",
            "next_action": "wait_review"
        }
        
    except json.JSONDecodeError as e:
        print(f"[ai_evaluation] JSON解析失败: {e}, 原始返回: {result_str[:200]}")
        return {
            "condition_grade": "B",
            "ai_valuation": 0,
            "valuation_reason": "AI评估解析异常，需人工评估",
            "ai_report": {"error": str(e), "raw_response": result_str[:500]},
            "current_step": "ai_evaluation_error",
            "review_status": "pending_ai_review",
            "next_action": "wait_review"
        }
    except Exception as e:
        print(f"[ai_evaluation] 评估失败: {e}")
        return {
            "condition_grade": "B",
            "ai_valuation": 0,
            "valuation_reason": f"AI评估失败: {str(e)}",
            "ai_report": {"error": str(e)},
            "current_step": "ai_evaluation_error",
            "review_status": "pending_ai_review",
            "next_action": "wait_review"
        }


def human_review_node(state: CarDealerState) -> dict:
    """人工审核节点（人在回路）"""
    print(f"[human_review] 等待人工审核, AI估价={state.get('ai_valuation')}")
    return {
        "current_step": "waiting_human_review",
        "next_action": "wait_review"
    }


def listing_agent_node(state: CarDealerState) -> dict:
    """车辆上架节点 - 生成展台效果图"""
    price = state.get('final_valuation') or state.get('ai_valuation', 0)
    
    print(f"[listing] 车辆上架, 定价={price}")
    
    # 获取第一张图片
    media_files = state.get("media_files", [])
    showcase_urls = []
    
    for i, media in enumerate(media_files):
        image_base64 = media.get("image_base64", "")
        if not image_base64:
            continue
    
        # 每张图用略微不同的提示词
        angle = media.get("angle", f"角度{i+1}")
        prompt = SHOWCASE_IMAGE_PROMPT.replace(
            "this car photo",
            f"this {angle} car photo"
        )
        
        try:
            url = model_client.generate_showcase_image(
                prompt=prompt,
                image_base64=image_base64,
            )
            showcase_urls.append({"angle": angle, "url": url})
            print(f"[listing] 展台图 {i+1}/{len(media_files)}: {url[:60]}...")
        except Exception as e:
            print(f"[listing] 展台图 {i+1} 失败: {e}")
    
    # 写入数据库
    if showcase_urls:
        try:
            from app.core.database import SessionLocal
            from app.models.vehicle import Vehicle
            import json as json_module
            import uuid
            db = SessionLocal()
            vehicle = db.query(Vehicle).filter(Vehicle.vin == state.get('vin')).first()
            if not vehicle:
                # 测试模式：数据库里没有就创建一个
                vehicle = Vehicle(
                    id=str(uuid.uuid4()),
                    vin=state.get('vin', ''),
                    brand=state.get('car_brand', ''),
                    model=state.get('car_model', ''),
                    review_status='approved',
                )
                db.add(vehicle)
                db.flush()

            vehicle.showcase_images = json_module.dumps(showcase_urls, ensure_ascii=False)
            vehicle.showcase_image_url = showcase_urls[0]["url"] if showcase_urls else None
            vehicle.final_valuation = state.get('final_valuation') or state.get('ai_valuation')
            vehicle.final_condition_grade = state.get('final_condition_grade') or state.get('condition_grade')
            db.commit()
            db.close()
            print(f"[listing] 已保存 {len(showcase_urls)} 张展台图")
        except Exception as e:
            print(f"[listing] 保存失败: {e}")
    
    print(f"[listing] 返回数据: showcase_images={showcase_urls}")

    return {
        "current_step": "listing_done",
        "next_action": "end",
        "showcase_images": showcase_urls,
    }


def recommendation_node(state: CarDealerState) -> dict:
    """智能推荐节点"""
    print(f"[recommendation] 生成推荐")
    return {
        "current_step": "recommendation_done",
        "next_action": "end"
    }


# ============================================================
# 条件路由函数
# ============================================================

def route_after_evaluation(state: CarDealerState) -> str:
    if state.get("next_action") == "wait_review":
        return "human_review"
    else:
        return "listing_agent"


def route_after_review(state: CarDealerState) -> str:
    review_status = state.get("review_status", "")
    if review_status == "approved":
        return "listing_agent"
    elif review_status == "rejected":
        return "ai_evaluation"
    else:
        return END


# ============================================================
# 构建图
# ============================================================

_sqlite_checkpointer = None

def get_checkpointer():
    global _sqlite_checkpointer
    if _sqlite_checkpointer is None:
        conn = sqlite3.connect("car_agent.db", check_same_thread=False)
        _sqlite_checkpointer = SqliteSaver(conn)
    return _sqlite_checkpointer


def build_graph(checkpointer=None, enable_interrupt=True):
    workflow = StateGraph(CarDealerState)
    
    workflow.add_node("media_analysis", media_analysis_node)
    workflow.add_node("ai_evaluation", ai_evaluation_node)
    workflow.add_node("human_review", human_review_node)
    workflow.add_node("listing_agent", listing_agent_node)
    workflow.add_node("recommendation", recommendation_node)
    
    workflow.add_edge(START, "media_analysis")
    workflow.add_edge("media_analysis", "ai_evaluation")
    
    workflow.add_conditional_edges(
        "ai_evaluation",
        route_after_evaluation,
        {"human_review": "human_review", "listing_agent": "listing_agent"}
    )
    
    workflow.add_conditional_edges(
        "human_review",
        route_after_review,
        {"listing_agent": "listing_agent", "ai_evaluation": "ai_evaluation", END: END}
    )
    
    workflow.add_edge("listing_agent", END)
    
    if checkpointer is None:
        checkpointer = get_checkpointer()
    
    if enable_interrupt:
        app = workflow.compile(
            checkpointer=checkpointer,
            interrupt_before=["human_review"]
        )
    else:
        app = workflow.compile(checkpointer=checkpointer)
    
    return app


graph_app = build_graph()