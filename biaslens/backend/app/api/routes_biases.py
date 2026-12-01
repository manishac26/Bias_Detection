from __future__ import annotations

from fastapi import APIRouter, Request

from app.schemas.bias import BiasListResponse

router = APIRouter(tags=["knowledge"])


@router.get("/biases", response_model=BiasListResponse)
def list_biases(request: Request) -> BiasListResponse:
    knowledge = request.app.state.knowledge_service
    note = (
        "Definitions are original summaries written for BiasLens. Sources are standard "
        "peer-reviewed literature where listed. The public Cognitive Biases Knowledge "
        "Dataset (CC BY-NC-SA 4.0) was inspected for structure and review status, but "
        "its text is not copied here. Support for a category describes a reasoning "
        "pattern, not a diagnosis."
    )
    return BiasListResponse(biases=knowledge.all(), note=note)
