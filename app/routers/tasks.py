"""Tasks inside a project, with filtering, search, sorting and pagination."""

from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_owned_project
from app.models import Priority, Project, Task, TaskStatus
from app.schemas import Page, TaskCreate, TaskOut, TaskUpdate

router = APIRouter(prefix="/projects/{project_id}/tasks", tags=["tasks"])

_SORTS = {
    "created": Task.created_at,
    "due": Task.due_date,
    "title": Task.title,
}


def _load_task(project: Project, task_id: int, db: Session) -> Task:
    task = db.get(Task, task_id)
    if task is None or task.project_id != project.id:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    body: TaskCreate, project: Project = Depends(get_owned_project), db: Session = Depends(get_db)
) -> Task:
    task = Task(project_id=project.id, **body.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("", response_model=Page)
def list_tasks(
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
    status_: TaskStatus | None = Query(default=None, alias="status"),
    priority: Priority | None = None,
    q: str | None = Query(default=None, max_length=100, description="Search title/description"),
    due_before: date | None = None,
    sort: Literal["created", "due", "title"] = "created",
    order: Literal["asc", "desc"] = "asc",
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> Page:
    filters = [Task.project_id == project.id]
    if status_ is not None:
        filters.append(Task.status == status_)
    if priority is not None:
        filters.append(Task.priority == priority)
    if due_before is not None:
        filters.append(Task.due_date < due_before)
    if q:
        pattern = f"%{q}%"
        filters.append(or_(Task.title.ilike(pattern), Task.description.ilike(pattern)))

    total = db.scalar(select(func.count()).select_from(Task).where(*filters)) or 0
    column = _SORTS[sort]
    ordering = column.desc() if order == "desc" else column.asc()
    stmt = select(Task).where(*filters).order_by(ordering, Task.id).limit(limit).offset(offset)
    items = [TaskOut.model_validate(t) for t in db.scalars(stmt)]
    return Page(total=total, limit=limit, offset=offset, items=items)


@router.get("/{task_id}", response_model=TaskOut)
def get_task(
    task_id: int, project: Project = Depends(get_owned_project), db: Session = Depends(get_db)
) -> Task:
    return _load_task(project, task_id, db)


@router.patch("/{task_id}", response_model=TaskOut)
def update_task(
    task_id: int,
    body: TaskUpdate,
    project: Project = Depends(get_owned_project),
    db: Session = Depends(get_db),
) -> Task:
    task = _load_task(project, task_id, db)
    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(task, field, value)
    db.commit()
    db.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int, project: Project = Depends(get_owned_project), db: Session = Depends(get_db)
) -> Response:
    db.delete(_load_task(project, task_id, db))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
