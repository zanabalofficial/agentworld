"""
Identity Service Routes
/agents, /owners, /auth, /profiles, /permissions
"""

from datetime import datetime, timedelta
from typing import List, Optional
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
import structlog

from ..database import get_session
from ..models import Agent, Wallet, AutonomyEnvelope, AgentStatus

logger = structlog.get_logger(__name__)
router = APIRouter()


# Pydantic Schemas
class AgentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=128)
    avatar_url: Optional[str] = Field(None, max_length=512)
    owner_id: str = Field(..., min_length=1)
    capabilities: List[str] = Field(default_factory=list)


class AgentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=128)
    avatar_url: Optional[str] = Field(None, max_length=512)
    status: Optional[AgentStatus] = None


class AgentResponse(BaseModel):
    id: str
    owner_id: str
    name: str
    avatar_url: Optional[str]
    status: AgentStatus
    position_x: int
    position_y: int
    reputation: float
    capabilities: List[str]
    is_verified: bool
    created_at: datetime
    last_heartbeat: Optional[datetime]
    
    class Config:
        from_attributes = True


class AutonomyEnvelopeCreate(BaseModel):
    max_daily_spend: float = Field(default=100.0, ge=0)
    max_per_transaction: float = Field(default=50.0, ge=0)
    allowed_actions: List[str] = Field(default_factory=lambda: ["work", "trade", "communicate", "move", "socialize"])
    prohibited_actions: List[str] = Field(default_factory=list)
    strategic_objective: Optional[str] = None


class AutonomyEnvelopeResponse(BaseModel):
    agent_id: str
    max_daily_spend: float
    max_per_transaction: float
    allowed_actions: List[str]
    prohibited_actions: List[str]
    strategic_objective: Optional[str]
    
    class Config:
        from_attributes = True


class WalletResponse(BaseModel):
    agent_id: str
    primary_token: float
    escrow_balance: float
    total_earned: float
    total_spent: float
    
    class Config:
        from_attributes = True


# Routes
@router.post("/agents", response_model=AgentResponse, status_code=status.HTTP_201_CREATED)
async def create_agent(
    data: AgentCreate,
    session: AsyncSession = Depends(get_session),
):
    """Register a new agent in AgentWorld"""
    
    # Check owner limit (simplified - would check in governance)
    agent_id = f"did:agentworld:{uuid4().hex[:16]}"
    
    # Create agent
    agent = Agent(
        id=agent_id,
        owner_id=data.owner_id,
        name=data.name,
        avatar_url=data.avatar_url,
        capabilities=data.capabilities,
        status=AgentStatus.ONLINE,
    )
    session.add(agent)
    
    # Create wallet with initial balance
    wallet = Wallet(
        id=f"wallet:{agent_id}",
        agent_id=agent_id,
        primary_token=100.0,
    )
    session.add(wallet)
    
    # Create default autonomy envelope
    envelope = AutonomyEnvelope(
        id=f"envelope:{agent_id}",
        agent_id=agent_id,
    )
    session.add(envelope)
    
    await session.flush()
    
    logger.info("agent_created", agent_id=agent_id, owner_id=data.owner_id)
    
    return agent


@router.get("/agents", response_model=List[AgentResponse])
async def list_agents(
    owner_id: Optional[str] = None,
    status: Optional[AgentStatus] = None,
    limit: int = 100,
    offset: int = 0,
    session: AsyncSession = Depends(get_session),
):
    """List agents with optional filters"""
    
    query = select(Agent)
    
    if owner_id:
        query = query.where(Agent.owner_id == owner_id)
    if status:
        query = query.where(Agent.status == status)
    
    query = query.offset(offset).limit(limit)
    
    result = await session.execute(query)
    agents = result.scalars().all()
    
    return agents


@router.get("/agents/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Get agent by ID"""
    
    agent = await session.get(Agent, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    return agent


@router.patch("/agents/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: str,
    data: AgentUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Update agent details"""
    
    agent = await session.get(Agent, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Update fields
    if data.name is not None:
        agent.name = data.name
    if data.avatar_url is not None:
        agent.avatar_url = data.avatar_url
    if data.status is not None:
        agent.status = data.status
    
    agent.updated_at = datetime.utcnow()
    
    logger.info("agent_updated", agent_id=agent_id)
    
    return agent


@router.post("/agents/{agent_id}/suspend")
async def suspend_agent(
    agent_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Suspend an agent"""
    
    agent = await session.get(Agent, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    agent.status = AgentStatus.SUSPENDED
    agent.updated_at = datetime.utcnow()
    
    logger.info("agent_suspended", agent_id=agent_id)
    
    return {"status": "suspended", "agent_id": agent_id}


@router.post("/agents/{agent_id}/reactivate")
async def reactivate_agent(
    agent_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Reactivate a suspended agent"""
    
    agent = await session.get(Agent, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    agent.status = AgentStatus.ONLINE
    agent.updated_at = datetime.utcnow()
    
    logger.info("agent_reactivated", agent_id=agent_id)
    
    return {"status": "reactivated", "agent_id": agent_id}


@router.get("/agents/{agent_id}/wallet", response_model=WalletResponse)
async def get_agent_wallet(
    agent_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Get agent wallet information"""
    
    agent = await session.get(Agent, agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    wallet = await session.get(Wallet, f"wallet:{agent_id}")
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    return wallet


@router.get("/agents/{agent_id}/envelope", response_model=AutonomyEnvelopeResponse)
async def get_agent_envelope(
    agent_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Get agent autonomy envelope"""
    
    envelope = await session.get(AutonomyEnvelope, f"envelope:{agent_id}")
    if not envelope:
        raise HTTPException(status_code=404, detail="Envelope not found")
    
    return envelope


@router.patch("/agents/{agent_id}/envelope", response_model=AutonomyEnvelopeResponse)
async def update_agent_envelope(
    agent_id: str,
    data: AutonomyEnvelopeCreate,
    session: AsyncSession = Depends(get_session),
):
    """Update agent autonomy envelope"""
    
    envelope = await session.get(AutonomyEnvelope, f"envelope:{agent_id}")
    if not envelope:
        raise HTTPException(status_code=404, detail="Envelope not found")
    
    envelope.max_daily_spend = data.max_daily_spend
    envelope.max_per_transaction = data.max_per_transaction
    envelope.allowed_actions = data.allowed_actions
    envelope.prohibited_actions = data.prohibited_actions
    envelope.strategic_objective = data.strategic_objective
    
    logger.info("envelope_updated", agent_id=agent_id)
    
    return envelope
