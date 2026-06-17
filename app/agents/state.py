from typing import TypedDict, List, Optional, Dict, Any
from datetime import datetime

class MediaFile(TypedDict):
    """单个媒体文件信息"""
    file_url: str
    media_type: str  # image, video, audio
    analysis_result: Optional[str]

class CarDealerState(TypedDict, total=False):
    """二手车AI Agent全局状态"""
    
    # === 任务标识 ===
    task_id: str                          # 本次评估任务ID
    session_id: str                       # 会话ID（用于LangGraph Checkpointer）
    vehicle_db_id: str                   # ← 新增：数据库中的车辆ID
    
    # === 原始输入 ===
    vin: str                              # 车架号
    media_files: List[Dict[str, Any]]     # 上传的媒体文件列表
    
    # === 多模态解析结果 ===
    asr_text: str                         # 录音转文字的文本
    ocr_text: str                         # 图片OCR识别的文字
    visual_description: str               # 图片/视频的视觉描述
    
    # === AI评估中间结果 ===
    car_brand: str                        # 识别的品牌
    car_model: str                        # 识别的车型
    car_year: int                         # 识别的年份
    condition_grade: str                  # 车况等级 A/B/C/D
    ai_valuation: float                   # AI预估价格
    valuation_reason: str                 # 估价依据
    ai_report: Dict[str, Any]             # 完整AI评估报告
    
    # === 人在回路相关 ===
    review_status: str                    # pending_ai_review / approved / rejected
    review_task_id: str                   # 审核任务ID
    reviewer_id: str                      # 审核人ID
    review_comment: str                   # 审核意见
    final_valuation: float                # 最终定价
    final_condition_grade: str            # 最终车况等级
    
    # === 流程控制 ===
    current_step: str                     # 当前步骤名称
    error_message: str                    # 错误信息
    next_action: str                      # 下一步动作：continue / wait_review / end