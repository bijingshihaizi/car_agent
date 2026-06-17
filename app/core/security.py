from fastapi import Depends, HTTPException, Header
from app.services.user_service import decode_simple_token

def get_current_user(authorization: str = Header(None)) -> dict:
    """从 Authorization 头中获取当前用户信息"""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="未登录，请提供 Bearer Token")
    token = authorization.replace("Bearer ", "")
    user = decode_simple_token(token)
    if not user:
        raise HTTPException(status_code=401, detail="Token无效或已过期")
    return user  # 返回 {"user_id": "...", "role": "..."}