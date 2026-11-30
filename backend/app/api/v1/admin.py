"""Administrator source management and observability endpoints."""

import uuid

from fastapi import APIRouter, Depends, status

from app.api.v1.deps import AdminUser, DbSession, require_admin
from app.repositories.audit_repository import AuditRepository
from app.schemas.admin import (
    AIFailureResponse,
    AIUsageSummaryResponse,
    AuditLogResponse,
    CrawlJobResponse,
    NewsSourceCreateRequest,
    NewsSourceResponse,
    NewsSourceUpdateRequest,
)
from app.services.admin_service import AdminService
from app.services.ingestion_service import NewsIngestionService

router = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])


@router.get("/sources", response_model=list[NewsSourceResponse])
def list_sources(db: DbSession) -> list[NewsSourceResponse]:
    """List all configured news sources."""
    return [NewsSourceResponse.model_validate(s) for s in AdminService(db).list_sources()]


@router.post(
    "/sources",
    response_model=NewsSourceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_source(
    payload: NewsSourceCreateRequest,
    admin_user: AdminUser,
    db: DbSession,
) -> NewsSourceResponse:
    """Register a new permitted RSS or API news source."""
    source = AdminService(db).create_source(actor_user_id=admin_user.id, payload=payload)
    return NewsSourceResponse.model_validate(source)


@router.patch("/sources/{source_id}", response_model=NewsSourceResponse)
def update_source(
    source_id: uuid.UUID,
    payload: NewsSourceUpdateRequest,
    admin_user: AdminUser,
    db: DbSession,
) -> NewsSourceResponse:
    """Update a permitted news source."""
    source = AdminService(db).update_source(
        actor_user_id=admin_user.id,
        source_id=source_id,
        payload=payload,
    )
    return NewsSourceResponse.model_validate(source)


@router.delete("/sources/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_source(
    source_id: uuid.UUID,
    admin_user: AdminUser,
    db: DbSession,
) -> None:
    """Remove a configured news source."""
    AdminService(db).delete_source(actor_user_id=admin_user.id, source_id=source_id)


@router.post("/sources/{source_id}/crawl", response_model=CrawlJobResponse)
def trigger_source_crawl(
    source_id: uuid.UUID,
    admin_user: AdminUser,
    db: DbSession,
) -> CrawlJobResponse:
    """Trigger immediate ingestion for a configured news source."""
    job = NewsIngestionService(db).ingest_source(source_id)
    AuditRepository(db).record(
        actor_user_id=admin_user.id,
        action="news_source.crawl_triggered",
        resource_type="crawl_job",
        resource_id=str(job.id),
        details={"source_id": str(source_id), "status": job.status},
    )
    return CrawlJobResponse.model_validate(job)


@router.get("/crawl-jobs", response_model=list[CrawlJobResponse])
def list_crawl_jobs(db: DbSession) -> list[CrawlJobResponse]:
    """List recent crawl jobs for operational visibility."""
    return [CrawlJobResponse.model_validate(j) for j in AdminService(db).list_crawl_jobs()]


@router.get("/ai-failures", response_model=list[AIFailureResponse])
def list_ai_failures(db: DbSession) -> list[AIFailureResponse]:
    """List failed AI adaptation tasks."""
    return [AIFailureResponse.model_validate(v) for v in AdminService(db).list_ai_failures()]


@router.get("/ai-usage", response_model=AIUsageSummaryResponse)
def get_ai_usage(db: DbSession) -> AIUsageSummaryResponse:
    """Return aggregate AI token consumption and estimated spend."""
    return AdminService(db).get_ai_usage_summary()


@router.get("/audit-logs", response_model=list[AuditLogResponse])
def list_audit_logs(db: DbSession) -> list[AuditLogResponse]:
    """List recent administrative audit events."""
    return [AuditLogResponse.model_validate(a) for a in AuditRepository(db).list_recent()]
