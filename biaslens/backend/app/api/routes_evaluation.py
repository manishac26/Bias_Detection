from __future__ import annotations

import json
import logging
from pathlib import Path

from fastapi import APIRouter, Request

from app.schemas.evaluation import EvaluationResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["evaluation"])

_EMPTY_NOTICE = (
    "No genuine evaluation results are available. Run scripts/evaluate_model.py on a "
    "held-out split. This page never fabricates performance metrics."
)


@router.get("/evaluation", response_model=EvaluationResponse)
def get_evaluation(request: Request) -> EvaluationResponse:
    settings = request.app.state.settings
    path = Path(settings.evaluation_path)
    if not path.exists():
        return EvaluationResponse(available=False, notice=_EMPTY_NOTICE)

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        data["available"] = True
        data.setdefault("warnings", [])
        model_status = request.app.state.model_service.status()
        if (
            data.get("model_version")
            and model_status.get("version")
            and data["model_version"] != model_status["version"]
        ):
            data["warnings"].append(
                "These metrics were generated for a different model version "
                f"({data['model_version']}); the current model is "
                f"{model_status['version']}. Re-run evaluation."
            )
        return EvaluationResponse.model_validate(data)
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        logger.warning("Could not read evaluation results: %s", type(exc).__name__)
        return EvaluationResponse(
            available=False,
            notice=(
                "Evaluation results exist but could not be read or validated. "
                "Re-run scripts/evaluate_model.py."
            ),
        )
