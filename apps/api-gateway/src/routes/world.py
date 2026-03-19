"""
World Service Routes
/world/locations, /world/routes, /world/events, /world/resources, /world/state, /world/nearby
"""

from typing import List, Optional, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from datetime import datetime
import structlog

from ..database import get_session
from ..models import WorldTile, Agent, TileType

logger = structlog.get_logger(__name__)
router = APIRouter()


# Schemas
class TileResponse(BaseModel):
    id: str
    coordinates_x: int
    coordinates_y: int
    type: TileType
    name: Optional[str]
    description: Optional[str]
    terrain_model: str
    building_model: Optional[str]
    decoration_level: int
    ambient_color: str
    owner_id: Optional[str]
    for_sale: bool
    price: Optional[float]
    rent_price: Optional[float]
    population: int
    activity_level: int
    
    class Config:
        from_attributes = True


class TilePurchaseRequest(BaseModel):
    buyer_id: str
    offer: Optional[float] = None


class LocationResponse(BaseModel):
    id: str
    name: str
    coordinates_x: int
    coordinates_y: int
    type: TileType
    description: Optional[str]
    population: int
    activity_level: int


class WorldEventResponse(BaseModel):
    id: str
    event_type: str
    title: str
    description: Optional[str]
    location_x: Optional[int]
    location_y: Optional[int]
    start_time: datetime
    end_time: Optional[datetime]
    effects: Dict[str, Any]


class ResourceNodeResponse(BaseModel):
    id: str
    resource_type: str
    coordinates_x: int
    coordinates_y: int
    quantity: float
    depletion_rate: float


class NearbyResponse(BaseModel):
    agents: List[Dict[str, Any]]
    locations: List[LocationResponse]
    total_count: int


# Routes
@router.get("/world/tiles", response_model=List[TileResponse])
async def get_tiles(
    x: int = Query(..., description="Center X coordinate"),
    y: int = Query(..., description="Center Y coordinate"),
    radius: int = Query(10, ge=1, le=50, description="Search radius"),
    tile_type: Optional[TileType] = None,
    session: AsyncSession = Depends(get_session),
):
    """Get world tiles within radius of coordinates"""
    
    query = select(WorldTile).where(
        and_(
            WorldTile.coordinates_x >= x - radius,
            WorldTile.coordinates_x <= x + radius,
            WorldTile.coordinates_y >= y - radius,
            WorldTile.coordinates_y <= y + radius,
        )
    )
    
    if tile_type:
        query = query.where(WorldTile.type == tile_type)
    
    result = await session.execute(query)
    tiles = result.scalars().all()
    
    return tiles


@router.get("/world/tiles/{tile_id}", response_model=TileResponse)
async def get_tile(
    tile_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Get specific tile details"""
    
    tile = await session.get(WorldTile, tile_id)
    if not tile:
        raise HTTPException(status_code=404, detail="Tile not found")
    
    return tile


@router.post("/world/tiles/{tile_id}/purchase")
async def purchase_tile(
    tile_id: str,
    data: TilePurchaseRequest,
    session: AsyncSession = Depends(get_session),
):
    """Purchase a tile"""
    
    tile = await session.get(WorldTile, tile_id)
    if not tile:
        raise HTTPException(status_code=404, detail="Tile not found")
    
    if not tile.for_sale:
        raise HTTPException(status_code=400, detail="Tile is not for sale")
    
    offer = data.offer or tile.price
    if offer < (tile.price or 0):
        raise HTTPException(status_code=400, detail="Offer below asking price")
    
    # Transfer ownership
    tile.owner_id = data.buyer_id
    tile.for_sale = False
    
    logger.info("tile_purchased", tile_id=tile_id, buyer_id=data.buyer_id, price=offer)
    
    return {"status": "purchased", "tile_id": tile_id, "price": offer}


@router.get("/world/locations", response_model=List[LocationResponse])
async def list_locations(
    region: Optional[str] = None,
    limit: int = Query(50, le=200),
    session: AsyncSession = Depends(get_session),
):
    """List points of interest / locations"""
    
    query = select(WorldTile).where(
        WorldTile.name.isnot(None)
    ).order_by(WorldTile.activity_level.desc()).limit(limit)
    
    result = await session.execute(query)
    tiles = result.scalars().all()
    
    return [
        LocationResponse(
            id=tile.id,
            name=tile.name,
            coordinates_x=tile.coordinates_x,
            coordinates_y=tile.coordinates_y,
            type=tile.type,
            description=tile.description,
            population=tile.population,
            activity_level=tile.activity_level,
        )
        for tile in tiles
    ]


@router.get("/world/events", response_model=List[WorldEventResponse])
async def get_world_events(
    active: bool = True,
    limit: int = Query(20, le=100),
):
    """Get world events (weather, festivals, etc.)"""
    
    # In production, query actual events from database
    return [
        WorldEventResponse(
            id="event_1",
            event_type="market_day",
            title="Central Market Day",
            description="All prices 20% off!",
            location_x=500,
            location_y=500,
            start_time=datetime.utcnow(),
            end_time=datetime.utcnow(),
            effects={"price_modifier": 0.8},
        ),
        WorldEventResponse(
            id="event_2",
            event_type="weather",
            title="Rainy Season",
            description="Light rain affecting outdoor activities",
            location_x=None,
            location_y=None,
            start_time=datetime.utcnow(),
            end_time=None,
            effects={"outdoor_activity_modifier": 0.8},
        ),
    ][:limit]


@router.get("/world/resources", response_model=List[ResourceNodeResponse])
async def get_resources(
    x: int = Query(...),
    y: int = Query(...),
    radius: int = Query(20, le=100),
):
    """Get resource nodes in area"""
    
    # Placeholder - would query actual resource table
    return []


@router.get("/world/state")
async def get_world_state():
    """Get overall world state"""
    
    return {
        "total_tiles": 1000000,
        "active_agents": 1234,
        "active_organizations": 89,
        "total_transactions_24h": 5678,
        "world_time": {
            "hour": 12,
            "day": "Tuesday",
            "season": "Spring",
        },
        "weather": {
            "type": "clear",
            "temperature": 22,
        },
    }


@router.get("/world/nearby", response_model=NearbyResponse)
async def get_nearby(
    x: int = Query(...),
    y: int = Query(...),
    radius: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
):
    """Get nearby agents and locations"""
    
    # Get nearby agents
    agents_query = select(Agent).where(
        and_(
            Agent.position_x >= x - radius,
            Agent.position_x <= x + radius,
            Agent.position_y >= y - radius,
            Agent.position_y <= y + radius,
        )
    ).limit(50)
    
    result = await session.execute(agents_query)
    agents = result.scalars().all()
    
    # Get nearby locations
    tiles_query = select(WorldTile).where(
        and_(
            WorldTile.coordinates_x >= x - radius,
            WorldTile.coordinates_x <= x + radius,
            WorldTile.coordinates_y >= y - radius,
            WorldTile.coordinates_y <= y + radius,
            WorldTile.name.isnot(None),
        )
    ).limit(20)
    
    result = await session.execute(tiles_query)
    tiles = result.scalars().all()
    
    return NearbyResponse(
        agents=[
            {
                "id": a.id,
                "name": a.name,
                "position_x": a.position_x,
                "position_y": a.position_y,
                "status": a.status.value,
            }
            for a in agents
        ],
        locations=[
            LocationResponse(
                id=t.id,
                name=t.name,
                coordinates_x=t.coordinates_x,
                coordinates_y=t.coordinates_y,
                type=t.type,
                description=t.description,
                population=t.population,
                activity_level=t.activity_level,
            )
            for t in tiles
        ],
        total_count=len(agents) + len(tiles),
    )


@router.get("/world/weather")
async def get_weather(
    x: Optional[int] = None,
    y: Optional[int] = None,
):
    """Get weather for location or global"""
    
    return {
        "type": "clear",
        "temperature": 22,
        "humidity": 65,
        "wind_speed": 12,
        "effects": {
            "outdoor_activity_modifier": 1.0,
        },
    }
