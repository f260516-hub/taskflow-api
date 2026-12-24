"""CRUD for projects plus a per-project statistics endpoint."""

from datetime import date

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, get_owned_project
from app.models import Priority, Project, Task, TaskStatus, User
from app.schemas import ProjectCreate, ProjectOut, ProjectStats, ProjectUpdate

router = APIRouter(prefix="/projects", tags=["projects"])


@router.post("", response_model=ProjectOut, status_code=status.HTTP_201_CREATED)
def create_project(
    body: ProjectCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> Project:
    project = Project(name=body.name, description=body.description, owner_id=user.id)
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("", response_model=list[ProjectOut])
def list_projects(
    user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> list[Project]:
    stmt = select(Project).where(Project.owner_id == user.id).order_by(Project.id)
    return list(db.scalars(stmt))


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project: Project = Depends(get_owned_project)) -> Project:
    return project


@router.patch("/{project_id}", response_model=ProjectOut)
def update_project(
    body: ProjectUpdate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> Project:
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(
    project: Project = Depends(get_owned_project), db: Session = Depends(get_db)
) -> Response:
    db.delete(project)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{project_id}/stats", response_model=ProjectStats)
def project_stats(
    project: Project = Depends(get_owned_project), db: Session = Depends(get_db)
) -> ProjectStats:
    def counts(column) -> dict[str, int]:
        rows = db.execute(
            select(column, func.count()).where(Task.project_id == project.id).group_by(column)
        )
        return {key.value: n for key, n in rows}

    by_status = {s.value: 0 for s in TaskStatus} | counts(Task.status)
    by_priority = {p.value: 0 for p in Priority} | counts(Task.priority)
    total = sum(by_status.values())
    overdue = db.scalar(
        select(func.count()).where(
            Task.project_id == project.id,
            Task.due_date < date.today(),
            Task.status != TaskStatus.done,
        )
    ) or 0
    rate = round(by_status["done"] / total, 4) if total else 0.0
    return ProjectStats(
        project_id=project.id,
        total=total,
        by_status=by_status,
        by_priority=by_priority,
        overdue=overdue,
        completion_rate=rate,
    )
