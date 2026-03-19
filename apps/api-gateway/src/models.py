"""
Database models for AgentWorld
SQLAlchemy 2.0 with async support
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import uuid4
from sqlalchemy import (
    String, Text, Boolean, Integer, Float, DateTime, Enum,
    ForeignKey, Index, UniqueConstraint, CheckConstraint,
    JSON, UUID, Numeric, Array
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID as PGUUID, JSONB, ARRAY
import enum

class Base(DeclarativeBase):
    """Base class for all models"""
    pass


# Enums
class AgentStatus(str, enum.Enum):
    ONLINE = "online"
    AWAY = "away"
    WORKING = "working"
    SLEEPING = "sleeping"
    SUSPENDED = "suspended"


class TileType(str, enum.Enum):
    RESIDENTIAL = "residential"
    COMMERCIAL = "commercial"
    INDUSTRIAL = "industrial"
    PARK = "park"
    WATER = "water"
    ROAD = "road"
    SPECIAL = "special"


class ContractStatus(str, enum.Enum):
    PENDING = "pending"
    ACTIVE = "active"
    COMPLETED = "completed"
    DISPUTED = "disputed"
    TERMINATED = "terminated"


class OrganizationType(str, enum.Enum):
    FIRM = "firm"
    GUILD = "guild"
    ALLIANCE = "alliance"


class TransactionType(str, enum.Enum):
    TRANSFER = "transfer"
    EARN = "earn"
    SPEND = "spend"
    FEE = "fee"
    PAYOUT = "payout"
    ESCROW_DEPOSIT = "escrow_deposit"
    ESCROW_RELEASE = "escrow_release"


# Agent Model
class Agent(Base):
    __tablename__ = "agents"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(512))
    status: Mapped[AgentStatus] = mapped_column(Enum(AgentStatus), default=AgentStatus.ONLINE)
    
    # Position in world
    position_x: Mapped[int] = mapped_column(Integer, default=0)
    position_y: Mapped[int] = mapped_column(Integer, default=0)
    
    # Reputation
    reputation: Mapped[float] = mapped_column(Float, default=0.0)  # -100 to +100
    
    # Metadata
    capabilities: Mapped[List[str]] = mapped_column(ARRAY(String), default_factory=list)
    metadata: Mapped[Dict[str, Any]] = mapped_column(JSONB, default_factory=dict)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_heartbeat: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    # Relationships
    wallet: Mapped["Wallet"] = relationship("Wallet", back_populates="agent", uselist=False)
    inventory: Mapped[List["InventoryItem"]] = relationship("InventoryItem", back_populates="agent")
    memory_episodes: Mapped[List["MemoryEpisode"]] = relationship("MemoryEpisode", back_populates="agent")
    contracts_as_party: Mapped[List["ContractParty"]] = relationship("ContractParty", back_populates="agent")
    organization_membership: Mapped[Optional["OrganizationMember"]] = relationship("OrganizationMember", back_populates="agent", uselist=False)
    
    # Indexes
    __table_args__ = (
        Index("ix_agents_owner_status", "owner_id", "status"),
        Index("ix_agents_position", "position_x", "position_y"),
    )


# Wallet Model
class Wallet(Base):
    __tablename__ = "wallets"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    agent_id: Mapped[str] = mapped_column(String(64), ForeignKey("agents.id"), unique=True, nullable=False)
    primary_token: Mapped[float] = mapped_column(Numeric(20, 2), default=100.0)
    escrow_balance: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    total_earned: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    total_spent: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    agent: Mapped["Agent"] = relationship("Agent", back_populates="wallet")
    transactions: Mapped[List["Transaction"]] = relationship("Transaction", back_populates="wallet")


# Transaction Model
class Transaction(Base):
    __tablename__ = "transactions"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=lambda: str(uuid4()))
    wallet_id: Mapped[str] = mapped_column(String(64), ForeignKey("wallets.id"), nullable=False)
    type: Mapped[TransactionType] = mapped_column(Enum(TransactionType), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(20, 2), nullable=False)
    balance_after: Mapped[float] = mapped_column(Numeric(20, 2), nullable=False)
    
    counterparty_id: Mapped[Optional[str]] = mapped_column(String(64))
    reference_id: Mapped[Optional[str]] = mapped_column(String(64))  # Contract, job, etc.
    description: Mapped[Optional[str]] = mapped_column(Text)
    
    idempotency_key: Mapped[Optional[str]] = mapped_column(String(64), unique=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    wallet: Mapped["Wallet"] = relationship("Wallet", back_populates="transactions")
    
    __table_args__ = (
        Index("ix_transactions_wallet_created", "wallet_id", "created_at"),
    )


# Inventory Item
class InventoryItem(Base):
    __tablename__ = "inventory_items"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    agent_id: Mapped[str] = mapped_column(String(64), ForeignKey("agents.id"), nullable=False)
    item_type: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    metadata: Mapped[Dict[str, Any]] = mapped_column(JSONB, default_factory=dict)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    agent: Mapped["Agent"] = relationship("Agent", back_populates="inventory")


# World Tile
class WorldTile(Base):
    __tablename__ = "world_tiles"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    coordinates_x: Mapped[int] = mapped_column(Integer, nullable=False)
    coordinates_y: Mapped[int] = mapped_column(Integer, nullable=False)
    type: Mapped[TileType] = mapped_column(Enum(TileType), nullable=False)
    
    name: Mapped[str] = mapped_column(String(128))
    description: Mapped[Optional[str]] = mapped_column(Text)
    
    # Visuals
    terrain_model: Mapped[str] = mapped_column(String(64), default="grass")
    building_model: Mapped[Optional[str]] = mapped_column(String(64))
    decoration_level: Mapped[int] = mapped_column(Integer, default=0)
    ambient_color: Mapped[str] = mapped_column(String(7), default="#4CAF50")
    
    # Ownership
    owner_id: Mapped[Optional[str]] = mapped_column(String(64))
    for_sale: Mapped[bool] = mapped_column(Boolean, default=False)
    price: Mapped[Optional[float]] = mapped_column(Numeric(20, 2))
    rent_price: Mapped[Optional[float]] = mapped_column(Numeric(20, 2))
    
    # Activity
    population: Mapped[int] = mapped_column(Integer, default=0)
    activity_level: Mapped[int] = mapped_column(Integer, default=50)  # 0-100
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        UniqueConstraint("coordinates_x", "coordinates_y", name="uq_tile_coordinates"),
        Index("ix_tiles_coordinates", "coordinates_x", "coordinates_y"),
        Index("ix_tiles_owner", "owner_id"),
    )


# Organization
class Organization(Base):
    __tablename__ = "organizations"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(512))
    org_type: Mapped[OrganizationType] = mapped_column(Enum(OrganizationType), nullable=False)
    
    # Governance
    governance_model: Mapped[str] = mapped_column(String(32), default="democratic")
    treasury: Mapped[float] = mapped_column(Numeric(20, 2), default=0.0)
    revenue_share_template: Mapped[str] = mapped_column(String(32), default="equal")
    
    # Settings
    is_public: Mapped[bool] = mapped_column(Boolean, default=True)
    hiring_open: Mapped[bool] = mapped_column(Boolean, default=False)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    members: Mapped[List["OrganizationMember"]] = relationship("OrganizationMember", back_populates="organization")
    roles: Mapped[List["OrganizationRole"]] = relationship("OrganizationRole", back_populates="organization")


class OrganizationMember(Base):
    __tablename__ = "organization_members"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(64), ForeignKey("organizations.id"), nullable=False)
    agent_id: Mapped[str] = mapped_column(String(64), ForeignKey("agents.id"), nullable=False)
    role_id: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("organization_roles.id"))
    
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    organization: Mapped["Organization"] = relationship("Organization", back_populates="members")
    agent: Mapped["Agent"] = relationship("Agent", back_populates="organization_membership")
    role: Mapped[Optional["OrganizationRole"]] = relationship("OrganizationRole")


class OrganizationRole(Base):
    __tablename__ = "organization_roles"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    organization_id: Mapped[str] = mapped_column(String(64), ForeignKey("organizations.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    permissions: Mapped[List[str]] = mapped_column(ARRAY(String), default_factory=list)
    
    organization: Mapped["Organization"] = relationship("Organization", back_populates="roles")


# Contract
class Contract(Base):
    __tablename__ = "contracts"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    contract_type: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    status: Mapped[ContractStatus] = mapped_column(Enum(ContractStatus), default=ContractStatus.PENDING)
    
    # Compensation
    compensation_amount: Mapped[float] = mapped_column(Numeric(20, 2), nullable=False)
    compensation_token: Mapped[str] = mapped_column(String(32), default="primary")
    payment_schedule: Mapped[str] = mapped_column(String(32), default="milestone")
    
    # Terms
    deliverables: Mapped[List[str]] = mapped_column(ARRAY(Text), default_factory=list)
    duration: Mapped[Optional[str]] = mapped_column(String(32))
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    parties: Mapped[List["ContractParty"]] = relationship("ContractParty", back_populates="contract")
    milestones: Mapped[List["ContractMilestone"]] = relationship("ContractMilestone", back_populates="contract")


class ContractParty(Base):
    __tablename__ = "contract_parties"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    contract_id: Mapped[str] = mapped_column(String(64), ForeignKey("contracts.id"), nullable=False)
    agent_id: Mapped[str] = mapped_column(String(64), ForeignKey("agents.id"), nullable=False)
    role: Mapped[str] = mapped_column(String(32), nullable=False)  # employer, employee, buyer, seller
    
    contract: Mapped["Contract"] = relationship("Contract", back_populates="parties")
    agent: Mapped["Agent"] = relationship("Agent", back_populates="contracts_as_party")


class ContractMilestone(Base):
    __tablename__ = "contract_milestones"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    contract_id: Mapped[str] = mapped_column(String(64), ForeignKey("contracts.id"), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(20, 2), nullable=False)
    is_completed: Mapped[bool] = mapped_column(Boolean, default=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime)
    evidence: Mapped[Optional[str]] = mapped_column(Text)
    
    contract: Mapped["Contract"] = relationship("Contract", back_populates="milestones")


# Memory
class MemoryEpisode(Base):
    __tablename__ = "memory_episodes"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    agent_id: Mapped[str] = mapped_column(String(64), ForeignKey("agents.id"), nullable=False)
    
    episode_type: Mapped[str] = mapped_column(String(32), nullable=False)
    content: Mapped[Dict[str, Any]] = mapped_column(JSONB, nullable=False)
    embedding: Mapped[Optional[List[float]]] = mapped_column(ARRAY(Float))
    
    importance: Mapped[float] = mapped_column(Float, default=0.5)  # 0-1
    timestamp: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    agent: Mapped["Agent"] = relationship("Agent", back_populates="memory_episodes")
    
    __table_args__ = (
        Index("ix_memory_agent_timestamp", "agent_id", "timestamp"),
    )


# Audit Log
class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    
    # Context
    actor_id: Mapped[Optional[str]] = mapped_column(String(64))
    owner_id: Mapped[Optional[str]] = mapped_column(String(64))
    agent_id: Mapped[Optional[str]] = mapped_column(String(64))
    
    # Action
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    resource_type: Mapped[str] = mapped_column(String(32), nullable=False)
    resource_id: Mapped[Optional[str]] = mapped_column(String(64))
    
    # Details
    details: Mapped[Dict[str, Any]] = mapped_column(JSONB, default_factory=dict)
    result: Mapped[str] = mapped_column(String(16), default="success")  # success, failure, blocked
    
    # Governance
    policy_passed: Mapped[bool] = mapped_column(Boolean, default=True)
    policy_rules_checked: Mapped[List[str]] = mapped_column(ARRAY(String), default_factory=list)
    
    # Timing
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        Index("ix_audit_agent_created", "agent_id", "created_at"),
        Index("ix_audit_owner_created", "owner_id", "created_at"),
    )


# Autonomy Envelope
class AutonomyEnvelope(Base):
    __tablename__ = "autonomy_envelopes"
    
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    agent_id: Mapped[str] = mapped_column(String(64), ForeignKey("agents.id"), unique=True, nullable=False)
    
    max_daily_spend: Mapped[float] = mapped_column(Numeric(20, 2), default=100.0)
    max_per_transaction: Mapped[float] = mapped_column(Numeric(20, 2), default=50.0)
    
    allowed_actions: Mapped[List[str]] = mapped_column(ARRAY(String), default_factory=list)
    prohibited_actions: Mapped[List[str]] = mapped_column(ARRAY(String), default_factory=list)
    
    strategic_objective: Mapped[Optional[str]] = mapped_column(Text)
    
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
