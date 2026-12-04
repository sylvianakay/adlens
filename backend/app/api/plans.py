"""POST /plans: make a media plan from the form. POST /plans/launch: create it on both platforms."""

import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import ValidationError

from app.config import settings
from app.database import get_connection
from app.mapping.launch import launch_plan
from app.planning.planner import make_plan
from app.planning.schema import MediaPlan, PlanRequest

router = APIRouter()


@router.post("/plans")
def create_plan(request: PlanRequest) -> MediaPlan:
    """The form is checked by FastAPI. The plan itself can still be refused, e.g. a budget too small."""
    try:
        return make_plan(request)
    except ValidationError as e:
        # A clear message for the user instead of a server error
        raise HTTPException(status_code=422, detail=[error["msg"] for error in e.errors()])


@router.post("/plans/launch")
def launch(plan: MediaPlan, conn: sqlite3.Connection = Depends(get_connection)) -> list[dict]:
    """The plan from the preview (maybe edited by the user) is checked again before anything is sent."""
    return launch_plan(conn, plan, settings.simulate_failure)
