from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.core.database import get_db
from app.services.model_client import model_client
from app.schemas.gateway import GatewayStats, GatewayLogsResponse, TokenStatsResponse

router = APIRouter(tags=["📊 系统统计"])

@router.get("/gateway/stats",
    summary="LLM调用统计",
    description="查看网关累计Token消耗、调用次数、费用",
    response_model=GatewayStats)
def gateway_stats():
    return model_client.get_stats()

@router.get("/gateway/logs",
    summary="最近调用日志",
    description="查看最近N次AI模型调用的详细日志",
    response_model=GatewayLogsResponse)
def gateway_logs(limit: int = Query(20, description="返回条数")):
    logs = model_client.call_logs[-limit:]
    return {"count": len(logs), "logs": logs[::-1]}

@router.post("/gateway/reset",
    summary="重置网关统计",
    description="将网关内存中的统计数据归零")
def gateway_reset():
    model_client.reset_stats()
    return {"status": "reset_ok"}

@router.get("/stats/tokens",
    summary="数据库Token用量统计",
    description="从数据库查询历史Token消耗（需TokenUsage模型）",
    response_model=TokenStatsResponse)
def get_token_stats(db: Session = Depends(get_db), days: int = Query(7, description="统计天数")):
    try:
        from app.models.token_usage import TokenUsage
        since = datetime.utcnow() - timedelta(days=days)
        records = db.query(TokenUsage).filter(TokenUsage.created_at >= since).all()
        total_prompt = sum(r.prompt_tokens for r in records)
        total_completion = sum(r.completion_tokens for r in records)
        total_cost = sum(r.estimated_cost for r in records)
        return {
            "period": f"最近{days}天",
            "total_requests": len(records),
            "total_prompt_tokens": total_prompt,
            "total_completion_tokens": total_completion,
            "total_tokens": total_prompt + total_completion,
            "estimated_cost_rmb": round(total_cost, 4),
        }
    except ImportError:
        # 如果模型未创建，返回空统计
        return {}