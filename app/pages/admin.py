from pathlib import Path

from fastapi import APIRouter, Depends, Request, HTTPException
from fastapi.responses import FileResponse, HTMLResponse

from app.core.authorisation import verify_admin, verify_teacher

ROOT = Path(__file__).resolve().parent.parent
BASE_DIR = ROOT.parent / "frontend" / "admin"

router = APIRouter(tags=["Admin pages"], prefix="/admin", dependencies=[Depends(verify_admin)])
teachers_router = APIRouter(tags=["Admin pages"], prefix="/admin", dependencies=[Depends(verify_teacher)])

@router.get("/", response_class=HTMLResponse)
async def serve_admin(request: Request):
    path = BASE_DIR / "menu" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

@teachers_router.get("/teacher_menu", response_class=HTMLResponse)
async def serve_teacher_menu(request: Request):
    path = BASE_DIR / "teacher_menu" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

@router.get("/teachers", response_class=HTMLResponse)
async def serve_teachers(request: Request):
    path = BASE_DIR / "teachers" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

@router.get("/subjects", response_class=HTMLResponse)
async def serve_subjects(request: Request):
    path = BASE_DIR / "subjects" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

@router.get("/classes", response_class=HTMLResponse)
async def serve_classes(request: Request):
    path = BASE_DIR / "classes" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

@router.get("/rooms", response_class=HTMLResponse)
async def serve_rooms(request: Request):
    path = BASE_DIR / "rooms" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

@router.get("/groups", response_class=HTMLResponse)
async def serve_groups(request: Request):
    path = BASE_DIR / "groups" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

@router.get("/timetable", response_class=HTMLResponse)
async def serve_timetable(request: Request):
    path = BASE_DIR / "timetable" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

@router.get("/substitutions", response_class=HTMLResponse)
async def serve_substitutions(request: Request):
    path = BASE_DIR / "substitutions" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

@router.get("/print_substitutions", response_class=HTMLResponse)
async def serve_print_substitutions(request: Request):
    path = BASE_DIR / "print_substitutions" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

@router.get("/documents", response_class=HTMLResponse)
async def serve_documents(request: Request):
    path = BASE_DIR / "documents" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

@router.get("/group_absences", response_class=HTMLResponse)
async def serve_group_absences(request: Request):
    path = BASE_DIR / "group_absences" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

@router.get("/shorten_lessons", response_class=HTMLResponse)
async def serve_shorten_lessons(request: Request):
    path = BASE_DIR / "shorten_lessons" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

@teachers_router.get("/rooms_reservation", response_class=HTMLResponse)
async def serve_rooms_reservation(request: Request):
    path = BASE_DIR / "rooms_reservation" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

@teachers_router.get("/interclass_matches", response_class=HTMLResponse)
async def serve_interclass_matches(request: Request):
    path = BASE_DIR / "interclass_matches" / "index.html"
    if path.exists():
        return FileResponse(path)
    raise HTTPException(status_code=404, detail="Page not found")

