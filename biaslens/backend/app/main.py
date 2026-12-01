"""FastAPI application factory for BiasLens."""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    routes_analyses,
    routes_analyze,
    routes_biases,
    routes_dataset,
    routes_evaluation,
    routes_health,
    routes_model,
)
from app.core.config import KNOWLEDGE_DIR, PROJECT_ROOT, Settings, get_settings
from app.core.logging import configure_logging
from app.database.session import init_db, make_engine, make_session_factory
from app.services.analysis_service import AnalysisService
from app.services.dataset_service import DatasetService
from app.services.explanation_service import ExplanationService
from app.services.knowledge_service import KnowledgeService
from app.services.llm_provider import LLMProvider
from app.services.model_service import ModelService
from app.services.training_service import TrainingService

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        engine = make_engine(settings.database_url)
        init_db(engine)
        session_factory = make_session_factory(engine)

        knowledge = KnowledgeService(KNOWLEDGE_DIR / "biases.json")
        provider = LLMProvider(settings)
        explanations = ExplanationService(knowledge, provider)
        datasets = DatasetService(settings)
        training = TrainingService(settings, datasets)
        model_service = ModelService(settings)

        if not model_service.available and settings.auto_train_demo:
            try:
                logger.info("No model found; training the synthetic demonstration model.")
                training.train_development()
                model_service.reload()
            except Exception as exc:  # noqa: BLE001 - startup must not crash
                logger.warning(
                    "Automatic demonstration training failed (%s). The API will report "
                    "the model as unavailable.",
                    type(exc).__name__,
                )

        analysis = AnalysisService(settings, model_service, knowledge, explanations)

        application.state.settings = settings
        application.state.engine = engine
        application.state.session_factory = session_factory
        application.state.knowledge_service = knowledge
        application.state.llm_provider = provider
        application.state.explanation_service = explanations
        application.state.dataset_service = datasets
        application.state.training_service = training
        application.state.model_service = model_service
        application.state.analysis_service = analysis

        logger.info(
            "%s %s started (model_available=%s, demo=%s)",
            settings.app_name,
            settings.app_version,
            model_service.available,
            (model_service.metadata or {}).get("demonstration_mode"),
        )
        try:
            yield
        finally:
            engine.dispose()
            logger.info("Application shutdown complete.")

    application = FastAPI(
        title="BiasLens API",
        version=settings.app_version,
        description=(
            "Explainable cognitive-bias detection over written decision reasoning. "
            "Predictions are probabilistic, text-pattern estimates and are not "
            "psychological diagnoses. See /api/biases and /api/model/status."
        ),
        lifespan=lifespan,
    )
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["*"],
    )

    prefix = settings.api_prefix
    application.include_router(routes_health.router, prefix=prefix)
    application.include_router(routes_biases.router, prefix=prefix)
    application.include_router(routes_analyze.router, prefix=prefix)
    application.include_router(routes_analyses.router, prefix=prefix)
    application.include_router(routes_model.router, prefix=prefix)
    application.include_router(routes_evaluation.router, prefix=prefix)
    application.include_router(routes_dataset.router, prefix=prefix)

    @application.get("/", include_in_schema=False)
    def root() -> dict:
        return {
            "name": settings.app_name,
            "version": settings.app_version,
            "docs": "/docs",
            "openapi": "/openapi.json",
            "api_prefix": prefix,
        }

    return application


app = create_app()


__all__ = ["app", "create_app"]
