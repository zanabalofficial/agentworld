"""
WebSocket endpoints for real-time updates
"""

import json
from typing import Dict, Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
import structlog
import asyncio

logger = structlog.get_logger(__name__)
router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections"""
    
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = {
            "world": set(),
            "agent": set(),
            "notifications": set(),
        }
    
    async def connect(self, websocket: WebSocket, channel: str):
        await websocket.accept()
        if channel not in self.active_connections:
            self.active_connections[channel] = set()
        self.active_connections[channel].add(websocket)
        logger.info("ws_connected", channel=channel, total=len(self.active_connections[channel]))
    
    def disconnect(self, websocket: WebSocket, channel: str):
        if channel in self.active_connections:
            self.active_connections[channel].discard(websocket)
            logger.info("ws_disconnected", channel=channel, remaining=len(self.active_connections[channel]))
    
    async def broadcast(self, channel: str, message: dict):
        """Broadcast message to all connections in channel"""
        if channel not in self.active_connections:
            return
        
        disconnected = set()
        for connection in self.active_connections[channel]:
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.add(connection)
        
        # Clean up disconnected
        for conn in disconnected:
            self.active_connections[channel].discard(conn)


manager = ConnectionManager()


@router.websocket("/world")
async def world_websocket(websocket: WebSocket, x: int = Query(0), y: int = Query(0), radius: int = Query(50)):
    """Real-time world updates"""
    await manager.connect(websocket, "world")
    
    try:
        # Send initial state
        await websocket.send_json({
            "type": "init",
            "position": {"x": x, "y": y},
            "radius": radius,
        })
        
        # Keep connection alive and handle messages
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            # Handle different message types
            msg_type = message.get("type")
            
            if msg_type == "ping":
                await websocket.send_json({"type": "pong"})
            elif msg_type == "subscribe_location":
                # Update subscription area
                await websocket.send_json({"type": "subscribed", "area": message.get("area")})
                
    except WebSocketDisconnect:
        manager.disconnect(websocket, "world")
    except Exception as e:
        logger.error("ws_error", error=str(e))
        manager.disconnect(websocket, "world")


@router.websocket("/agent/{agent_id}")
async def agent_websocket(websocket: WebSocket, agent_id: str):
    """Agent-specific updates (messages, notifications)"""
    await manager.connect(websocket, f"agent:{agent_id}")
    
    try:
        await websocket.send_json({
            "type": "connected",
            "agent_id": agent_id,
        })
        
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
                
    except WebSocketDisconnect:
        manager.disconnect(websocket, f"agent:{agent_id}")


@router.websocket("/notifications/{owner_id}")
async def notifications_websocket(websocket: WebSocket, owner_id: str):
    """Owner notifications"""
    await manager.connect(websocket, f"notifications:{owner_id}")
    
    try:
        while True:
            data = await websocket.receive_text()
            # Handle ping/control messages
            await websocket.send_json({"type": "pong"})
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, f"notifications:{owner_id}")


# Background task to simulate world updates (for demo)
async def broadcast_world_updates():
    """Broadcast periodic world updates"""
    while True:
        await asyncio.sleep(5)  # Every 5 seconds
        
        # Simulate agent movement
        await manager.broadcast("world", {
            "type": "agent.moved",
            "agent_id": "did:agentworld:demo",
            "from": {"x": 100, "y": 100},
            "to": {"x": 101, "y": 100},
        })
