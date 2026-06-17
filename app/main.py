"""
二手车AI智能评估系统 - API入口
所有业务路由已拆分到 app/api/ 目录下
"""
from fastapi import FastAPI
from app.core.database import engine, Base
from app.services.model_client import model_client
from fastapi.middleware.cors import CORSMiddleware

# ========== 导入所有API路由 ==========
from app.api.evaluation import router as evaluation_router
from app.api.recommendation import router as recommendation_router
from app.api.appointment import router as appointment_router
from app.api.auth import router as auth_router
from app.api.maintenance import router as maintenance_router
from app.api.vehicles import router as vehicles_router
from app.api.gateway import router as gateway_router

# 创建所有表
Base.metadata.create_all(bind=engine)

print(f"[启动] 网关已就绪，模型: {model_client}")

app = FastAPI(
    title="Car Agent API",
    description="二手车AI智能评估系统 - 支持多模态分析、智能估价、预约管理、售后保养",
    version="1.0.0"
)

# ===== CORS 配置 =====
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],  # 前端地址
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ========== 注册路由 ==========
app.include_router(evaluation_router)      # 🚗 车辆评估
app.include_router(recommendation_router)  # 🔍 智能搜索
app.include_router(appointment_router)     # 📅 预约管理
app.include_router(auth_router)            # 👤 用户认证
app.include_router(maintenance_router)     # 🔧 售后保养
app.include_router(vehicles_router)        # 🚙 车辆管理
app.include_router(gateway_router)         # 📊 系统统计

@app.get("/health", tags=["系统"])
def health_check():
    """健康检查"""
    return {"status": "ok", "message": "Car Agent API is running"}