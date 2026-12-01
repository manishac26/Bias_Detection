from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, File, Request, UploadFile

from app.schemas.evaluation import DatasetValidationResponse

router = APIRouter(tags=["dataset"])


@router.post("/dataset/validate", response_model=DatasetValidationResponse)
async def validate_dataset(
    request: Request,
    file: UploadFile = File(...),
) -> DatasetValidationResponse:
    content = await file.read()
    filename = Path(file.filename or "upload").name
    result = request.app.state.dataset_service.validate_upload(filename, content)
    return DatasetValidationResponse.model_validate(result)
