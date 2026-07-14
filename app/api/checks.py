from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.domain.enums import Program
from app.schemas.checks import CheckDetailResponse, CheckListItemResponse, ErrorResponse
from app.services.checks import create_check, get_check, list_checks, to_detail_response

router = APIRouter(prefix="/api/checks", tags=["checks"])


@router.post(
    "",
    response_model=CheckDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Проверить пакет документов",
    responses={
        400: {"model": ErrorResponse, "description": "Не переданы файлы"},
        422: {"description": "Ошибка валидации multipart/form-data"},
    },
)
def create_document_check(
    program: Annotated[Program, Form(description="Программа кредитования")],
    files: Annotated[list[UploadFile], File(description="Документы пакета")],
    db: Annotated[Session, Depends(get_db)],
) -> CheckDetailResponse:
    if not files or all(not upload.filename for upload in files):
        raise HTTPException(status_code=400, detail="Не передано ни одного файла")
    check = create_check(db, program, files)
    return to_detail_response(check)


@router.get(
    "",
    response_model=list[CheckListItemResponse],
    summary="Получить историю проверок",
)
def get_checks(db: Annotated[Session, Depends(get_db)]) -> list[CheckListItemResponse]:
    return list_checks(db)


@router.get(
    "/{check_id}",
    response_model=CheckDetailResponse,
    summary="Получить результат проверки",
    responses={404: {"model": ErrorResponse, "description": "Проверка не найдена"}},
)
def get_document_check(
    check_id: UUID,
    db: Annotated[Session, Depends(get_db)],
) -> CheckDetailResponse:
    check = get_check(db, check_id)
    if check is None:
        raise HTTPException(status_code=404, detail="Проверка не найдена")
    return to_detail_response(check)
