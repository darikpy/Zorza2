import locale
import os.path
import subprocess
import sys
from pathlib import Path

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.authorisation import verify_admin, verify_teacher
from app.core.config import Documents, Timings
from app.core.config import Main
from app.db import delete_outdated
from samples.bells import setup_bells


def install_locale():
    if sys.platform != "linux":
        return

    commands = [
        ["sudo", "apt-get", "install", "-y", "locales"],
        ["sudo", "locale-gen", f"{Main.LANGUAGE_CODE}.UTF-8"],
        ["sudo", "update-locale"]
    ]

    for cmd in commands:
        try:
            subprocess.run(cmd, check=True)
        except subprocess.CalledProcessError as e:
            print(f"Error while executing {cmd[1]}: {e}")
            break
        except FileNotFoundError:
            print(f"Error: Command {cmd[0]} not found.")
            break


def setup_polish_locale():
    try:
        result = subprocess.run(["locale", "-a"], capture_output=True, text=True)

        if f"{Main.LANGUAGE_CODE}.utf8" not in result.stdout.lower():
            install_locale()

        locale.setlocale(locale.LC_COLLATE, f"{Main.LANGUAGE_CODE}.UTF-8")

    except Exception as e:
        error_msg = str(e).split("\n")[0]
        print(f"Could not setup polish locale, continuing with default: {error_msg}")

setup_polish_locale()

async def setup_db():
    await setup_bells()
    await delete_outdated()

def setup_scheduler():
    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        delete_outdated,
        "cron",
        hour=Timings.OUTDATED_DELETE_HOUR,
        minute=Timings.OUTDATED_DELETE_MINUTE,
        second=Timings.OUTDATED_DELETE_SECOND
    )
    scheduler.start()


def add_middleware(app_instance: FastAPI, redirect_url: str = "/"):
    class Redirect404Middleware(BaseHTTPMiddleware):
        async def dispatch(self, request: Request, call_next):
            response = await call_next(request)
            if response.status_code == 404:
                return RedirectResponse(url=redirect_url)
            return response

    app_instance.add_middleware(Redirect404Middleware)


def setup_public_application(app_instance: FastAPI):
    from app.api.public import public_timetable_api_router, public_documents_api_router, public_interclass_matches_api_router, public_contact_api_router
    from app.pages import pages_router

    app_instance.include_router(pages_router)
    app_instance.include_router(public_contact_api_router)
    app_instance.include_router(public_documents_api_router)
    app_instance.include_router(public_interclass_matches_api_router)
    app_instance.include_router(public_timetable_api_router)
    
    app_instance.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"]
    )
    static_mappings = {
        "/public/home/static": "public/home/static",
        "/public/timetable/static": "public/timetable/static",
        "/public/documents/static": "public/documents/static",
        "/public/interclass_matches/static": "public/interclass_matches/static",
        "/public/bells/static": "public/bells/static",
        "/public/display/static": "public/display/static",
        "/public/about/static": "public/about/static",
        "/public/contact/static": "public/contact/static",
    }

    CURRENT_DIR = Path(__file__).resolve().parent

    for url, path in static_mappings.items():
        full_path = CURRENT_DIR / "frontend" / path
        if full_path.exists():
            app_instance.mount(url, StaticFiles(directory=str(full_path)), name=url[1:])


def setup_admin_application(app_instance: FastAPI):
    from app.api.admin import (
        classes_api_router,
        documents_api_router,
        group_absences_api_router,
        groups_api_router,
        interclass_matches_api_router,
        openapi_router,
        rooms_api_router,
        rooms_reservation_api_router,
        shorten_lessons_api_router,
        subjects_api_router,
        substitutions_api_router,
        teachers_api_router,
        timetable_api_router,
    )
    from app.pages import admin_router, pages_router, teachers_router, login_router
    
    app_instance.include_router(login_router)

    admin_protected_routers = [
        admin_router,
        classes_api_router,
        documents_api_router,
        group_absences_api_router,
        groups_api_router,
        openapi_router,
        pages_router,
        rooms_api_router,
        shorten_lessons_api_router,
        subjects_api_router,
        substitutions_api_router,
        teachers_api_router,
        timetable_api_router,
    ]
    
    teachers_protected_routers = [
        interclass_matches_api_router,
        rooms_reservation_api_router,
        teachers_router
    ]

    for router in admin_protected_routers:
        app_instance.include_router(
            router,
            dependencies=[Depends(verify_admin)]
        )
    
    for router in teachers_protected_routers:
        app_instance.include_router(
            router,
            dependencies=[Depends(verify_teacher)]
        )
    
    app_instance.add_middleware(
        CORSMiddleware,
        allow_origins=["*"], # Should be restricted in production
        allow_methods=["*"],
        allow_headers=["*"],
        allow_credentials=True
    )

    static_mappings = {
        "/admin/login/static": "admin/login/static",
        "/admin/menu/static": "admin/menu/static",
        "/admin/teacher_menu/static/": "admin/teacher_menu/static",
        "/admin/teachers/static": "admin/teachers/static",
        "/admin/subjects/static": "admin/subjects/static",
        "/admin/rooms/static": "admin/rooms/static",
        "/admin/classes/static": "admin/classes/static",
        "/admin/groups/static": "admin/groups/static",
        "/admin/timetable/static": "admin/timetable/static",
        "/admin/substitutions/static": "admin/substitutions/static",
        "/admin/print_substitutions/static": "admin/print_substitutions/static",
        "/admin/documents/static": "admin/documents/static",
        "/admin/group_absences/static": "admin/group_absences/static",
        "/admin/shorten_lessons/static": "admin/shorten_lessons/static",
        "/admin/rooms_reservation/static": "admin/rooms_reservation/static",
        "/admin/interclass_matches/static": "admin/interclass_matches/static",
    }

    CURRENT_DIR = Path(__file__).resolve().parent

    for url, path in static_mappings.items():
        full_path = CURRENT_DIR / "frontend" / path
        if full_path.exists():
            app_instance.mount(url, StaticFiles(directory=str(full_path)), name=url[1:])
    
    if not os.path.exists(Documents.LOCAL_PATH):
        os.makedirs(Documents.LOCAL_PATH)
    app_instance.mount(Documents.PUBLIC_URL, StaticFiles(directory=str(Documents.LOCAL_PATH)), name="documents")


