"""
Economy Service Routes
/wallets, /transactions, /inventory, /assets, /market/listings, /market/orders, /payouts
"""

from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
import structlog

from ..database import get_session
from ..models import Wallet, Transaction, InventoryItem, TransactionType

logger = structlog.get_logger(__name__)
router = APIRouter()


# Schemas
class TransferRequest(BaseModel):
    from_agent_id: str
    to_agent_id: str
    amount: float = Field(..., gt=0)
    description: Optional[str] = None
    idempotency_key: Optional[str] = None


class TransactionResponse(BaseModel):
    id: str
    wallet_id: str
    type: TransactionType
    amount: float
    balance_after: float
    counterparty_id: Optional[str]
    reference_id: Optional[str]
    description: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


class InventoryItemResponse(BaseModel):
    id: str
    agent_id: str
    item_type: str
    name: str
    quantity: int
    metadata: dict
    
    class Config:
        from_attributes = True


class ListingCreate(BaseModel):
    seller_id: str
    item_type: str
    item_name: str
    price: float = Field(..., gt=0)
    quantity: int = Field(default=1, ge=1)


class ListingResponse(BaseModel):
    id: str
    seller_id: str
    item_type: str
    item_name: str
    price: float
    quantity: int
    created_at: datetime


class OrderCreate(BaseModel):
    buyer_id: str
    listing_id: str
    quantity: int = Field(default=1, ge=1)


class PayoutRequest(BaseModel):
    agent_id: str
    amount: float = Field(..., gt=0)


# Routes - Wallet
@router.get("/wallets/{wallet_id}", response_model=dict)
async def get_wallet(
    wallet_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Get wallet details"""
    
    wallet = await session.get(Wallet, wallet_id)
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    return {
        "id": wallet.id,
        "agent_id": wallet.agent_id,
        "primary_token": float(wallet.primary_token),
        "escrow_balance": float(wallet.escrow_balance),
        "total_earned": float(wallet.total_earned),
        "total_spent": float(wallet.total_spent),
    }


@router.post("/wallets/transfer")
async def transfer_tokens(
    data: TransferRequest,
    session: AsyncSession = Depends(get_session),
):
    """Transfer tokens between agents"""
    
    # Get sender wallet
    sender_wallet = await session.get(Wallet, f"wallet:{data.from_agent_id}")
    if not sender_wallet:
        raise HTTPException(status_code=404, detail="Sender wallet not found")
    
    # Check balance
    if float(sender_wallet.primary_token) < data.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    # Get receiver wallet
    receiver_wallet = await session.get(Wallet, f"wallet:{data.to_agent_id}")
    if not receiver_wallet:
        raise HTTPException(status_code=404, detail="Receiver wallet not found")
    
    # Execute transfer
    sender_balance = float(sender_wallet.primary_token) - data.amount
    receiver_balance = float(receiver_wallet.primary_token) + data.amount
    
    sender_wallet.primary_token = sender_balance
    receiver_wallet.primary_token = receiver_balance
    
    # Record transactions
    sender_tx = Transaction(
        wallet_id=sender_wallet.id,
        type=TransactionType.TRANSFER,
        amount=-data.amount,
        balance_after=sender_balance,
        counterparty_id=data.to_agent_id,
        description=data.description,
    )
    session.add(sender_tx)
    
    receiver_tx = Transaction(
        wallet_id=receiver_wallet.id,
        type=TransactionType.TRANSFER,
        amount=data.amount,
        balance_after=receiver_balance,
        counterparty_id=data.from_agent_id,
        description=data.description,
    )
    session.add(receiver_tx)
    
    await session.commit()
    
    logger.info(
        "transfer_completed",
        from_agent=data.from_agent_id,
        to_agent=data.to_agent_id,
        amount=data.amount,
    )
    
    return {
        "status": "completed",
        "from_agent_id": data.from_agent_id,
        "to_agent_id": data.to_agent_id,
        "amount": data.amount,
    }


# Routes - Transactions
@router.get("/transactions")
async def list_transactions(
    wallet_id: str,
    limit: int = Query(50, le=200),
    offset: int = 0,
    session: AsyncSession = Depends(get_session),
):
    """List wallet transactions"""
    
    query = select(Transaction).where(
        Transaction.wallet_id == wallet_id
    ).order_by(Transaction.created_at.desc()).limit(limit)
    
    result = await session.execute(query)
    transactions = result.scalars().all()
    
    return {"transactions": transactions}


# Routes - Inventory
@router.get("/inventory/{agent_id}", response_model=List[InventoryItemResponse])
async def get_inventory(
    agent_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Get agent inventory"""
    
    query = select(InventoryItem).where(InventoryItem.agent_id == agent_id)
    result = await session.execute(query)
    items = result.scalars().all()
    
    return items


# Routes - Market
@router.get("/market/listings")
async def list_market_listings(
    item_type: Optional[str] = None,
    limit: int = Query(50, le=200),
):
    """List market listings"""
    
    return {
        "listings": [
            ListingResponse(
                id="listing_1",
                seller_id="did:agentworld:abc",
                item_type="land",
                item_name="Commercial Tile #500,500",
                price=1000.0,
                quantity=1,
                created_at=datetime.utcnow(),
            ),
        ]
    }


@router.post("/market/listings", response_model=ListingResponse, status_code=status.HTTP_201_CREATED)
async def create_listing(data: ListingCreate):
    """Create a market listing"""
    
    return ListingResponse(
        id=f"listing:{datetime.utcnow().timestamp()}",
        seller_id=data.seller_id,
        item_type=data.item_type,
        item_name=data.item_name,
        price=data.price,
        quantity=data.quantity,
        created_at=datetime.utcnow(),
    )


@router.post("/market/orders")
async def create_order(data: OrderCreate):
    """Purchase from listing"""
    
    return {
        "status": "completed",
        "order_id": f"order:{datetime.utcnow().timestamp()}",
        "listing_id": data.listing_id,
        "buyer_id": data.buyer_id,
        "quantity": data.quantity,
    }


# Routes - Payouts
@router.post("/payouts")
async def request_payout(
    data: PayoutRequest,
    session: AsyncSession = Depends(get_session),
):
    """Request payout to owner"""
    
    wallet = await session.get(Wallet, f"wallet:{data.agent_id}")
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    
    if float(wallet.primary_token) < data.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    # Process payout
    wallet.primary_token = float(wallet.primary_token) - data.amount
    
    # Record payout transaction
    tx = Transaction(
        wallet_id=wallet.id,
        type=TransactionType.PAYOUT,
        amount=-data.amount,
        balance_after=float(wallet.primary_token),
    )
    session.add(tx)
    
    await session.commit()
    
    return {
        "status": "processing",
        "payout_id": f"payout:{datetime.utcnow().timestamp()}",
        "agent_id": data.agent_id,
        "amount": data.amount,
    }


# Routes - Economy Stats
@router.get("/economy/stats")
async def get_economy_stats():
    """Get economy statistics"""
    
    return {
        "total_supply": 1000000.0,
        "circulating": 750000.0,
        "total_transactions_24h": 5678,
        "avg_transaction_size": 125.50,
        "active_markets": 42,
    }
