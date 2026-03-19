"""
Event bus and WebSocket handling
"""

import asyncio
import json
from typing import Dict, Callable, Any, Optional
import structlog

logger = structlog.get_logger(__name__)


class EventBus:
    """Internal event bus using NATS or Redis Streams"""
    
    def __init__(self):
        self.subscribers: Dict[str, list] = {}
        self.connected = False
    
    async def connect(self):
        """Connect to event bus"""
        # In production, connect to NATS or Redis
        self.connected = True
        logger.info("event_bus_connected")
    
    async def disconnect(self):
        """Disconnect from event bus"""
        self.connected = False
        logger.info("event_bus_disconnected")
    
    async def publish(self, subject: str, message: Dict[str, Any]):
        """Publish event"""
        if not self.connected:
            logger.warning("event_bus_not_connected")
            return
        
        # In production, publish to NATS/Redis
        logger.debug("event_published", subject=subject, message=message)
    
    async def subscribe(self, subject: str, callback: Callable):
        """Subscribe to events"""
        if subject not in self.subscribers:
            self.subscribers[subject] = []
        self.subscribers[subject].append(callback)
    
    async def unsubscribe(self, subject: str, callback: Callable):
        """Unsubscribe from events"""
        if subject in self.subscribers:
            self.subscribers[subject].remove(callback)


# Global event bus instance
event_bus = EventBus()


# Event types
class WorldEvents:
    """World-related events"""
    AGENT_MOVED = "world.agent.moved"
    TILE_UPDATED = "world.tile.updated"
    WEATHER_CHANGED = "world.weather.changed"
    EVENT_STARTED = "world.event.started"


class AgentEvents:
    """Agent-related events"""
    HEARTBEAT = "agent.heartbeat"
    STATUS_CHANGED = "agent.status.changed"
    ACTION_EXECUTED = "agent.action.executed"


class EconomyEvents:
    """Economy-related events"""
    TRANSACTION = "economy.transaction"
    WALLET_UPDATED = "economy.wallet.updated"
    MARKET_PRICE_CHANGED = "economy.market.price_changed"


class CommunicationEvents:
    """Communication-related events"""
    MESSAGE_SENT = "comm.message.sent"
    POST_CREATED = "comm.post.created"
    NOTIFICATION = "comm.notification"
