from datetime import datetime

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import limiter
from app.db import InterclassMatch
from app.db import get_session
from app.schemas.admin_schemas import InterclassMatch as InterclassMatchAdminModel, Default
from app.schemas.public_schemas import InterclassMatches as InterclassMatchPublicModel
from app.services import InterclassMatchesDB

router = APIRouter(tags=["Interclass Matches"], prefix="/api/public/interclass_matches")

@router.get(
    "/get_all",
    response_model=list[InterclassMatchPublicModel.InterclassMatchPublicResponse],
    summary="Get All Interclass Matches",
    description="Returns all interclass matches."
)
async def get_all(session: AsyncSession = Depends(get_session)):
    records = await InterclassMatchesDB.get_all_interclass_matches(approved=True, session=session)
    return [
        InterclassMatchPublicModel.InterclassMatchPublicResponse(
            id=r.id,
            date=r.date,
            type=r.type,
            class_one=r.class_one,
            class_two=r.class_two,
        )
        for r in records
    ]


@router.post(
    "/suggest_match",
    response_model=Default.DefaultResponse,
    summary="Suggest Interclass match",
    description="User can suggest interclass match and admin must approve it before it will be published."
)
@limiter.limit("2/hour; 5/day")
async def suggest_match(request: Request, data: InterclassMatchAdminModel.InterclassMatchSchema,  session: AsyncSession = Depends(get_session)):
    if data.date < datetime.now():
        return JSONResponse(
            status_code=400,
            content=Default.DefaultResponse(status="error", message="Cannot suggest interclass match for past date.").model_dump()
        )
    
    new_record = InterclassMatch(
        date=data.date,
        type=data.type,
        class_one=data.class_one,
        class_two=data.class_two,
        approved=False
    )
    await InterclassMatchesDB.add_interclass_match(new_record, session)
    return Default.DefaultResponse(status="success", message="Interclass match suggested successfully.")

