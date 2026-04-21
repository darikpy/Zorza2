from datetime import datetime, timedelta

from fastapi import Depends
from fastapi import Request, status
from fastapi.responses import RedirectResponse
from jose import jwt
from passlib.context import CryptContext

from app.core.config import Main, Timings

SECRET_KEY = Main.SECRET_KEY 
ALGORITHM = "HS256"

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class RedirectException(Exception):
    def __init__(self, url: str):
        self.url = url

async def redirect_exception_handler(request: Request, exc: RedirectException):
    return RedirectResponse(url=exc.url, status_code=status.HTTP_303_SEE_OTHER)

def hash_password(password: str):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def create_access_token(data: dict, request: Request, expire_minutes: int = Timings.ADMIN_ACCESS_TOKEN_EXPIRE_MINUTES):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=expire_minutes)
    client_ip = get_client_ip(request)
    to_encode.update({
        "exp": expire,
        "client_ip": client_ip
    })
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def decode_access_token(token: str):
    payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    return payload

def get_current_user(request: Request):
    token = request.cookies.get("access_token")
    next_url = f"/login?next={request.url.path}"

    if not token:
        raise RedirectException(url=next_url)

    try:
        user_data = decode_access_token(token)
        if not user_data:
            raise RedirectException(url=next_url)
        return user_data
    except Exception:
        raise RedirectException(url=next_url)

def get_user_or_none(request: Request):
    try:
        token = request.cookies.get("access_token")
        if not token:
            return None
        return decode_access_token(token)
    except Exception:
        return None


def get_client_ip(request: Request) -> str:
    """Nginx should be configured to set the X-Forwarded-For header with the client's IP address."""
    x_forwarded_for = request.headers.get("X-Forwarded-For")
    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()

    x_real_ip = request.headers.get("X-Real-IP")
    if x_real_ip:
        return x_real_ip

    return request.client.host if request.client else "127.0.0.1"

def verify_admin(request: Request, user=Depends(get_current_user)):
    if user.get("teacher"):
        raise RedirectException(url=f"/admin/teacher_menu")
    
    if not user.get("admin") or user.get("client_ip") != get_client_ip(request):
        raise RedirectException(url=f"/login?next={request.url.path}")

    return user

def verify_teacher(request: Request, user=Depends(get_current_user)):
    if not (user.get("teacher") or user.get("admin")) or user.get("client_ip") != get_client_ip(request):
        raise RedirectException(url=f"/login?next={request.url.path}")
    return user
