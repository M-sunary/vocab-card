"""
认证相关 API
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
import httpx
from jose import jwt
from datetime import datetime, timedelta

from ..database import get_db
from ..config import settings
from ..models import User
from ..schemas import WxLoginRequest, TokenResponse, UserInfo

router = APIRouter(prefix="/auth", tags=["认证"])


def create_access_token(user_id: int) -> str:
    """创建 JWT token"""
    expire = datetime.utcnow() + timedelta(days=settings.ACCESS_TOKEN_EXPIRE_DAYS)
    payload = {
        "sub": str(user_id),
        "exp": expire
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def get_current_user(token: str, db: Session) -> User:
    """从 token 获取当前用户"""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = int(payload.get("sub"))
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=401, detail="用户不存在")
        return user
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="无效的认证凭据")


@router.post("/login", response_model=TokenResponse)
async def wx_login(request: WxLoginRequest, db: Session = Depends(get_db)):
    """
    微信小程序登录

    1. 用 code 换取 openid
    2. 查找或创建用户
    3. 返回 JWT token
    """
    # 调用微信接口获取 openid
    wx_url = "https://api.weixin.qq.com/sns/jscode2session"
    params = {
        "appid": settings.WX_APP_ID,
        "secret": settings.WX_APP_SECRET,
        "js_code": request.code,
        "grant_type": "authorization_code"
    }

    async with httpx.AsyncClient() as client:
        response = await client.get(wx_url, params=params)
        data = response.json()

    if "errcode" in data and data["errcode"] != 0:
        raise HTTPException(status_code=400, detail=f"微信登录失败: {data.get('errmsg', '未知错误')}")

    openid = data.get("openid")
    if not openid:
        raise HTTPException(status_code=400, detail="获取 openid 失败")

    # 查找或创建用户
    user = db.query(User).filter(User.openid == openid).first()
    if not user:
        user = User(openid=openid, union_id=data.get("unionid"))
        db.add(user)
        db.commit()
        db.refresh(user)

    # 创建 token
    token = create_access_token(user.id)

    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserInfo)
async def get_me(token: str, db: Session = Depends(get_db)):
    """获取当前用户信息"""
    user = get_current_user(token, db)
    return user
