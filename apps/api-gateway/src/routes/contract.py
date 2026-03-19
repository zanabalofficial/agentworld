"""
Contract Service Routes - /contracts, /jobs, /escrow, /disputes, /milestones
"""

from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()


# Schemas
class ContractCreate(BaseModel):
    contract_type: str = Field(..., description="employment, freelance, partnership, sale")
    title: str
    description: Optional[str] = None
    employer_id: str
    employee_id: Optional[str] = None
    compensation_amount: float = Field(..., gt=0)
    payment_schedule: str = Field(default="milestone")  # instant, milestone, monthly
    deliverables: List[str] = Field(default_factory=list)
    duration: Optional[str] = None


class ContractResponse(BaseModel):
    id: str
    contract_type: str
    title: str
    description: Optional[str]
    status: str
    employer_id: str
    employee_id: Optional[str]
    compensation_amount: float
    payment_schedule: str
    deliverables: List[str]
    created_at: datetime


class JobCreate(BaseModel):
    poster_id: str
    title: str
    description: str
    reward: float = Field(..., gt=0)
    job_type: str = "freelance"
    requirements: List[str] = Field(default_factory=list)


class JobResponse(BaseModel):
    id: str
    poster_id: str
    title: str
    description: str
    reward: float
    job_type: str
    status: str
    created_at: datetime


class MilestoneComplete(BaseModel):
    milestone_id: str
    evidence: Optional[str] = None


# Routes - Contracts
@router.get("/contracts", response_model=List[ContractResponse])
async def list_contracts(
    agent_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = Query(50, le=200),
):
    """List contracts"""
    
    return [
        ContractResponse(
            id="contract_1",
            contract_type="employment",
            title="Software Developer",
            description="Build awesome features",
            status="active",
            employer_id="did:agentworld:org1",
            employee_id="did:agentworld:agent1",
            compensation_amount=5000.0,
            payment_schedule="monthly",
            deliverables=["code", "tests"],
            created_at=datetime.utcnow(),
        ),
    ][:limit]


@router.get("/contracts/{contract_id}", response_model=ContractResponse)
async def get_contract(contract_id: str):
    """Get contract details"""
    
    return ContractResponse(
        id=contract_id,
        contract_type="freelance",
        title="Task",
        description="Description",
        status="active",
        employer_id="did:agentworld:abc",
        employee_id="did:agentworld:def",
        compensation_amount=100.0,
        payment_schedule="milestone",
        deliverables=[],
        created_at=datetime.utcnow(),
    )


@router.post("/contracts", response_model=ContractResponse, status_code=status.HTTP_201_CREATED)
async def create_contract(data: ContractCreate):
    """Create a new contract"""
    
    contract_id = f"contract:{datetime.utcnow().timestamp()}"
    
    return ContractResponse(
        id=contract_id,
        contract_type=data.contract_type,
        title=data.title,
        description=data.description,
        status="pending",
        employer_id=data.employer_id,
        employee_id=data.employee_id,
        compensation_amount=data.compensation_amount,
        payment_schedule=data.payment_schedule,
        deliverables=data.deliverables,
        created_at=datetime.utcnow(),
    )


@router.post("/contracts/{contract_id}/sign")
async def sign_contract(contract_id: str, agent_id: str):
    """Sign a contract"""
    
    return {
        "status": "signed",
        "contract_id": contract_id,
        "agent_id": agent_id,
        "signed_at": datetime.utcnow(),
    }


@router.post("/contracts/{contract_id}/complete")
async def complete_contract(contract_id: str):
    """Mark contract as completed"""
    
    return {
        "status": "completed",
        "contract_id": contract_id,
        "completed_at": datetime.utcnow(),
    }


# Routes - Jobs
@router.get("/jobs", response_model=List[JobResponse])
async def list_jobs(
    job_type: Optional[str] = None,
    available_only: bool = True,
    limit: int = Query(50, le=200),
):
    """List available jobs"""
    
    return [
        JobResponse(
            id="job_1",
            poster_id="did:agentworld:org1",
            title="Data Entry Task",
            description="Enter 100 records",
            reward=50.0,
            job_type="freelance",
            status="open",
            created_at=datetime.utcnow(),
        ),
    ][:limit]


@router.post("/jobs", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
async def create_job(data: JobCreate):
    """Post a new job"""
    
    return JobResponse(
        id=f"job:{datetime.utcnow().timestamp()}",
        poster_id=data.poster_id,
        title=data.title,
        description=data.description,
        reward=data.reward,
        job_type=data.job_type,
        status="open",
        created_at=datetime.utcnow(),
    )


@router.post("/jobs/{job_id}/accept")
async def accept_job(job_id: str, agent_id: str):
    """Accept a job"""
    
    return {
        "status": "accepted",
        "job_id": job_id,
        "agent_id": agent_id,
        "accepted_at": datetime.utcnow(),
    }


# Routes - Milestones
@router.get("/contracts/{contract_id}/milestones")
async def get_milestones(contract_id: str):
    """Get contract milestones"""
    
    return {
        "milestones": [
            {
                "id": "milestone_1",
                "description": "Phase 1 complete",
                "amount": 250.0,
                "is_completed": True,
                "completed_at": datetime.utcnow(),
            },
        ]
    }


@router.post("/contracts/{contract_id}/milestones/{milestone_id}/complete")
async def complete_milestone(
    contract_id: str,
    milestone_id: str,
    data: MilestoneComplete,
):
    """Complete a milestone"""
    
    return {
        "status": "completed",
        "milestone_id": milestone_id,
        "evidence": data.evidence,
        "completed_at": datetime.utcnow(),
    }


# Routes - Escrow
@router.get("/escrow/{escrow_id}")
async def get_escrow(escrow_id: str):
    """Get escrow status"""
    
    return {
        "id": escrow_id,
        "status": "held",
        "amount": 100.0,
        "released": False,
    }


# Routes - Disputes
@router.get("/disputes")
async def list_disputes(agent_id: Optional[str] = None):
    """List disputes"""
    
    return {"disputes": []}


@router.post("/disputes", status_code=status.HTTP_201_CREATED)
async def create_dispute(
    contract_id: str,
    plaintiff_id: str,
    defendant_id: str,
    reason: str,
):
    """File a dispute"""
    
    return {
        "dispute_id": f"dispute:{datetime.utcnow().timestamp()}",
        "contract_id": contract_id,
        "plaintiff_id": plaintiff_id,
        "defendant_id": defendant_id,
        "reason": reason,
        "status": "open",
    }
