from __future__ import annotations

from pydantic import BaseModel


class SubTask(BaseModel):
    subtask_id: str
    description: str
    task_type: str


class ProblemSpec(BaseModel):
    problem_id: str
    title: str
    raw_text: str
    subtasks: list[SubTask] = []
    constraints: list[str] = []
    deliverables: list[str] = []
    obligations: list[str] = []
