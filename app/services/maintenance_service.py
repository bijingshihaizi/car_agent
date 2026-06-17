"""
售后保养服务
支持：保养计划生成 + 保养知识咨询
"""
import json
from typing import Dict, Any, Optional
from app.services.model_client import model_client
from app.services.rag_service import rag_service


# 保养计划生成提示词
MAINTENANCE_PLAN_PROMPT = """你是一个资深的汽车售后服务顾问。根据以下车辆信息和保养知识库，生成一份详细的保养计划。

## 车辆信息
- 品牌: {brand}
- 车型: {model}
- 年份: {year}
- 里程: {mileage}km
- 车况: {condition}

## 保养知识库参考
{knowledge}

## 要求
1. 根据里程和年份推荐近期需要做的保养项目
2. 区分“立即执行”和“近期检查”两类
3. 给出费用预估（参考市场价）
4. 给出保养周期建议

请以JSON格式返回：
{{
  "urgent_items": [
    {{"item": "项目名称", "reason": "原因", "estimated_cost": "预估费用区间", "priority": "high/medium"}}
  ],
  "upcoming_items": [
    {{"item": "项目名称", "due_at": "预计到期里程/时间", "estimated_cost": "预估费用区间"}}
  ],
  "maintenance_schedule": "保养周期建议",
  "total_estimated_cost": "近期总费用预估",
  "special_notes": ["特殊注意事项"],
  "summary": "一句话总结"
}}

只返回JSON。"""


def generate_maintenance_plan(
    brand: str,
    model: str,
    year: Optional[int] = None,
    mileage: Optional[int] = None,
    condition: str = "B",
) -> Dict[str, Any]:
    """
    根据车辆信息生成保养计划
    
    参数:
        brand: 品牌
        model: 车型
        year: 年份
        mileage: 当前里程
        condition: 车况等级
    
    返回:
        保养计划
    """
    # 1. RAG检索保养知识
    query_parts = []
    if mileage:
        if mileage > 80000:
            query_parts.append("高里程 大保养 变速箱油")
        elif mileage > 60000:
            query_parts.append("大保养 制动液 火花塞")
        elif mileage > 30000:
            query_parts.append("大保养")
        else:
            query_parts.append("常规保养")
    
    query = " ".join(query_parts)
    knowledge_docs = rag_service.search_maintenance(
        brand=brand,
        query=query,
        top_k=5,
    )
    
    # 也检索通用保养知识
    general_docs = rag_service.search_maintenance(
        brand="通用",
        query=query,
        top_k=3,
    )
    
    # 合并去重
    seen_ids = set()
    all_docs = []
    for doc in knowledge_docs + general_docs:
        if doc["id"] not in seen_ids:
            seen_ids.add(doc["id"])
            all_docs.append(doc)
    
    # 构建知识文本
    knowledge_text = "\n\n".join([
        f"【{d['brand']} - {d['category']}】\n{d['content']}"
        for d in all_docs[:6]
    ])
    
    # 2. 调用AI生成保养计划
    prompt = MAINTENANCE_PLAN_PROMPT.format(
        brand=brand,
        model=model,
        year=year or "未知",
        mileage=mileage or "未知",
        condition=condition,
        knowledge=knowledge_text,
    )
    
    try:
        result_str = model_client.chat(
            messages=prompt,
            system_prompt="你是一个专业的汽车售后服务顾问。",
            json_mode=True,
        )
        
        clean = result_str.strip()
        if clean.startswith("```"):
            lines = clean.split("\n")
            clean = "\n".join(lines[1:]) if len(lines) > 1 else clean
            if clean.endswith("```"):
                clean = clean[:-3]
        
        result = json.loads(clean.strip())
        
        return {
            "brand": brand,
            "model": model,
            "year": year,
            "mileage": mileage,
            "knowledge_sources": len(all_docs),
            **result
        }
        
    except Exception as e:
        return {
            "brand": brand,
            "model": model,
            "year": year,
            "mileage": mileage,
            "error": str(e),
            "urgent_items": [],
            "upcoming_items": [],
            "summary": f"保养计划生成失败: {str(e)}"
        }


def ask_maintenance_question(question: str, brand: Optional[str] = None) -> str:
    """
    自然语言保养咨询
    
    参数:
        question: 用户问题
        brand: 车辆品牌（可选）
    
    返回:
        AI回答
    """
    # RAG检索相关知识
    knowledge_docs = rag_service.search_maintenance(
        brand=brand or "通用",
        query=question,
        top_k=5,
    )
    
    knowledge_text = "\n\n".join([
        f"【{d['brand']} - {d['category']}】\n{d['content']}"
        for d in knowledge_docs
    ])
    
    system_prompt = f"""你是一个专业的汽车售后服务顾问。
请根据以下保养知识库回答用户问题。
如果知识库没有相关信息，请基于你的专业知识回答。

## 保养知识库
{knowledge_text}
"""
    
    result = model_client.chat(
        messages=question,
        system_prompt=system_prompt,
        json_mode=False,
    )
    
    return result