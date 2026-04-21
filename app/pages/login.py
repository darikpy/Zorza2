from pathlib import Path

from fastapi import APIRouter, Depends, Request, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorisation import create_access_token, get_client_ip, get_user_or_none
from app.core.config import Main, Timings
from app.db import get_session
from app.schemas import Login
from app.services import AdminDB

ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = ROOT.parent / "frontend" / "admin"

router = APIRouter(tags=["Login"], prefix="/login")

@router.get("/", response_class=HTMLResponse)
async def serve_login(request: Request, user=Depends(get_user_or_none)):
    if user:
        ip_valid = user.get("client_ip") == get_client_ip(request)
        if not ip_valid:
            response = FileResponse(BASE_DIR / "login" / "index.html")
            if not (BASE_DIR / "login" / "index.html").exists():
                raise HTTPException(status_code=404, detail="Login page not found")
            response.delete_cookie("access_token")
            return response
        if user.get("admin"):
            return RedirectResponse(url="/admin")
        if user.get("teacher"):
            return RedirectResponse(url="/admin/teacher_menu")

    path = BASE_DIR / "login" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Login page not found")

@router.post("/", include_in_schema=False)
async def handle_login(response: Response, login_request: Login.LoginRequest, request: Request, session: AsyncSession = Depends(get_session)):
    login = login_request.login
    password = login_request.password
    user = await AdminDB.verify_admin(login, password, session=session)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid credentials")

    role = user.role.lower()
    max_age = Timings.ADMIN_ACCESS_TOKEN_EXPIRE_MINUTES
    if role == "teacher":
        max_age = Timings.TEACHER_ACCESS_TOKEN_EXPIRE_MINUTES

    token = create_access_token(data={"id": user.id, "name": user.name, role: True}, request=request, expire_minutes=max_age)

    response.set_cookie(
        key="access_token",
        value=token,
        httponly=True,
        max_age=max_age * 60,  # Seconds
        samesite="lax",
        secure=Main.HTTPS  # Should be True in production with HTTPS
    )
    return {"status": "success", "role": role}

