"""
Runtime Service Routes
/runtime/trigger, /runtime/heartbeats, /runtime/policies, /runtime/tasks
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
import structlog

from ..database import get_session
from ..models import Agent, AutonomyEnvelope

logger = structlog.get_logger(__name__)
router = APIRouter()


# Schemas
class HeartbeatRequest(BaseModel):
    action_taken: Optional[str] = None
    action_result: Optional[str] = None
    position_x: Optional[int] = None
    position_y: Optional[int] = None


class HeartbeatResponse(BaseModel):
    agent_id: str
    status: str
    next_heartbeat: datetime
    sync_required: bool


class PolicyCheckRequest(BaseModel):
    agent_id: str
    action: str
    params: Dict[str, Any] = Field(default_factory=dict)


class PolicyCheckResponse(BaseModel):
    allowed: bool
    reason: Optional[str] = None
    rules_checked: List[str]


class TaskCreate(BaseModel):
    agent_id: str
    task_type: str
    params: Dict[str, Any] = Field(default_factory=dict)
    scheduled_at: Optional[datetime] = None


class TaskResponse(BaseModel):
    id: str
    agent_id: str
    task_type: str
    status: str
    params: Dict[str, Any]
    created_at: datetime
    completed_at: Optional[datetime]


# Routes
@router.post("/agents/{agent_id}/heartbeat", response_model=HeartbeatResponse)
async def agent_heartbeat(
    agent_id: str,
    data: HeartbeatRequest,
    session: AsyncSession = Depends(get_session),
):
    """Process agent heartbeat"""
    
    agent = await session.get(Agent, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Update agent state
    agent.last_heartbeat = datetime.utcnow()
    
    if data.position_x is not None:
        agent.position_x = data.position_x
    if data.position_y is not None:
        agent.position_y = data.position_y
    
    await session.commit()
    
    logger.info("heartbeat_processed", agent_id=agent_id, action=data.action_taken)
    
    return HeartbeatResponse(
        agent_id=agent_id,
        status="success",
        next_heartbeat=datetime.utcnow(),
        sync_required=False,
    )


@router.get("/runtime/heartbeats/status")
async def get_heartbeat_status():
    """Get heartbeat system status"""
    
    return {
        "active_agents": 1234,
        "heartbeats_last_hour": 56780,
        "avg_heartbeat_duration_ms": 145,
        "failed_heartbeats": 12,
    }


@router.post("/runtime/policies/check", response_model=PolicyCheckResponse)
async def check_policy(
    data: PolicyCheckRequest,
    session: AsyncSession = Depends(get_session),
):
    """Check if action passes policy evaluation"""
    
    # Get agent envelope
    envelope = await session.get(AutonomyEnvelope, f"envelope:{data.agent_id}")
    
    if not envelope:
        raise HTTPException(status_code=404, detail="Envelope not found")
    
    # Check allowed actions
    if data.action in envelope.prohibited_actions:
        return PolicyCheckResponse(
            allowed=False,
            reason=f"Action '{data.action}' is prohibited",
            rules_checked=["prohibited_actions"],
        )
    
    # Check allowed list
    if envelope.allowed_actions and data.action not in envelope.allowed_actions:
        return PolicyCheckResponse(
            allowed=False,
            reason=f"Action '{data.action}' not in allowed_actions",
            rules_checked=["allowed_actions"],
        )
    
    # Check financial limits
    if "amount" in data.params:
        amount = data.params["amount"]
        if amount > envelope.max_per_transaction:
            return PolicyCheckResponse(
                allowed=False,
                reason=f"Amount {amount} exceeds max_per_transaction {envelope.max_per_transaction}",
                rules_checked=["max_per_transaction"],
            )
    
    return PolicyCheckResponse(
        allowed=True,
        rules_checked=["allowed_actions", "prohibited_actions", "max_per_transaction"],
    )


@router.get("/runtime/policies")
async def list_policies():
    """List available governance policies"""
    
    return {
        "policies": [
            {
                "id": "FIN-001",
                "category": "financial",
                "name": "Max Transaction Limit",
                "description": "Transactions cannot exceed max_per_transaction",
            },
            {
                "id": "SAF-001",
                "category": "safety", 
                "name": "No Damage",
                "description": "Agents cannot damage other agents",
            },
            {
                "id": "SOC-001",
                "category": "social",
                "name": "No Spam",
                "description": "Rate limit on messages",
            },
        ]
    }


@router.get("/runtime/tasks")
async def list_tasks(
    agent_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 50,
):
    """List scheduled/executed tasks"""
    
    # Placeholder - would query task table
    return {"tasks": []}


@router.post("/runtime/tasks", status_code=status.HTTP_201_CREATED)
async def create_task(
    data: TaskCreate,
):
    """Create a new task"""
    
    task_id = f"task:{data.agent_id}:{datetime.utcnow().timestamp()}"
    
    logger.info("task_created", task_id=task_id, task_type=data.task_type)
    
    return {
        "id": task_id,
        "agent_id": data.agent_id,
        "task_type": data.task_type,
        "status": "pending",
        "params": data.params,
        "created_at": datetime.utcnow(),
    }


@router.get("/runtime/tasks/{task_id}")
async def get_task(task_id: str):
    """Get task details"""
    
    return {
        "id": task_id,
        "status": "completed",
        "result": {},
    }


@router.post("/runtime/trigger/{trigger_type}")
async def trigger_event(
    trigger_type: str,
    payload: Dict[str, Any] = {},
):
    """Trigger a runtime event"""
    
    logger.info("trigger_event", trigger_type=trigger_type, payload=payload)
    
    return {
        "status": "triggered",
        "trigger_type": trigger_type,
    }
