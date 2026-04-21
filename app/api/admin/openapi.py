from fastapi import Depends, APIRouter
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.openapi.utils import get_openapi
from fastapi.requests import Request

from app.core.authorisation import verify_admin

router = APIRouter(tags=["Admin Documentation"], prefix="/admin")

@router.get("/openapi.json", include_in_schema=False)
async def get_open_api_endpoint(request: Request, admin=Depends(verify_admin)):
    return get_openapi(
        title="Admin API",
        version="1.0.0",
        routes=request.app.routes,
    )

@router.get("/docs", include_in_schema=False)
async def get_protected_docs(admin=Depends(verify_admin)):
    return get_swagger_ui_html(
        openapi_url="/admin/openapi.json", 
        title="Admin Documentation",
        swagger_js_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js",
        swagger_css_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css",
    )