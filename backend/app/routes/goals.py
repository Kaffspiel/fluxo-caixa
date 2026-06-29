from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Goal
from app.schemas import GoalCreate, GoalUpdate, GoalResponse

router = APIRouter(prefix="/goals", tags=["goals"])


@router.get("/", response_model=list[GoalResponse])
async def list_goals(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Goal).order_by(Goal.deadline))
    goals = result.scalars().all()
    return [
        GoalResponse(
            **{k: v for k, v in g.__dict__.items() if k != "_sa_instance_state"},
            progress_pct=round((g.current_amount / g.target_amount * 100), 2) if g.target_amount > 0 else 0,
        )
        for g in goals
    ]


@router.post("/", response_model=GoalResponse, status_code=201)
async def create_goal(data: GoalCreate, db: AsyncSession = Depends(get_db)):
    goal = Goal(**data.model_dump())
    db.add(goal)
    await db.flush()
    await db.refresh(goal)
    return GoalResponse(
        **{k: v for k, v in goal.__dict__.items() if k != "_sa_instance_state"},
        progress_pct=0,
    )


@router.put("/{goal_id}", response_model=GoalResponse)
async def update_goal(goal_id: int, data: GoalUpdate, db: AsyncSession = Depends(get_db)):
    goal = await db.get(Goal, goal_id)
    if not goal:
        raise HTTPException(404, "Meta não encontrada")
    for key, val in data.model_dump(exclude_unset=True).items():
        setattr(goal, key, val)
    await db.flush()
    await db.refresh(goal)
    progress = round((goal.current_amount / goal.target_amount * 100), 2) if goal.target_amount > 0 else 0
    return GoalResponse(
        **{k: v for k, v in goal.__dict__.items() if k != "_sa_instance_state"},
        progress_pct=progress,
    )


@router.put("/{goal_id}/add", response_model=GoalResponse)
async def add_to_goal(goal_id: int, amount: float, db: AsyncSession = Depends(get_db)):
    goal = await db.get(Goal, goal_id)
    if not goal:
        raise HTTPException(404, "Meta não encontrada")
    goal.current_amount += amount
    await db.flush()
    await db.refresh(goal)
    progress = round((goal.current_amount / goal.target_amount * 100), 2) if goal.target_amount > 0 else 0
    return GoalResponse(
        **{k: v for k, v in goal.__dict__.items() if k != "_sa_instance_state"},
        progress_pct=progress,
    )


@router.delete("/{goal_id}", status_code=204)
async def delete_goal(goal_id: int, db: AsyncSession = Depends(get_db)):
    goal = await db.get(Goal, goal_id)
    if not goal:
        raise HTTPException(404, "Meta não encontrada")
    await db.delete(goal)
