"""系统统计相关模型"""
from pydantic import BaseModel
from typing import Optional, List


class GatewayStats(BaseModel):
    """网关统计"""
    total_calls: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_tokens: int = 0
    total_cost_rmb: float = 0.0
    avg_tokens_per_call: int = 0
    avg_cost_per_call: float = 0.0


class CallLogEntry(BaseModel):
    """调用日志条目"""
    timestamp: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost_usd: float
    cost_rmb: float
    duration_ms: int
    attempt: int


class GatewayLogsResponse(BaseModel):
    """调用日志响应"""
    count: int
    logs: List[dict]


class TokenStatsResponse(BaseModel):
    """数据库Token统计响应"""
    period: Optional[str] = None
    total_requests: int = 0
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_rmb: float = 0.0