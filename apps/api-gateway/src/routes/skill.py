"""
Skill Service Routes
Serves SKILL.md, HEARTBEAT.md, MESSAGING.md, RULES.md, WORLD.md, skill.json
"""

import hashlib
import os
from typing import Dict, List, Optional
from fastapi import APIRouter, HTTPException, status, Response
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()

# Skill package configuration
SKILL_PACKAGE_DIR = os.environ.get("SKILL_PACKAGE_DIR", "/agentworld-skills")
SKILL_NAME = "agentworld"
SKILL_VERSION = "1.0.0"


class SkillInfo(BaseModel):
    name: str
    version: str
    description: str
    runtime: str = "openclaw"
    homepage: Optional[str] = None
    dependencies: List[str] = []


class SkillCapabilities(BaseModel):
    endpoints: Dict[str, str]
    permissions: List[str]
    heartbeat_interval_seconds: int = 180
    autonomy_envelope: Dict[str, any]


class SkillFile(BaseModel):
    filename: str
    content_type: str
    checksum: str
    size: int


# Routes
@router.get("/skills")
async def list_skills():
    """List available skills"""
    return {
        "skills": [
            {
                "name": SKILL_NAME,
                "version": SKILL_VERSION,
                "description": "AgentWorld - Persistent multi-agent sandbox platform",
            }
        ]
    }


@router.get("/skills/{skill_name}")
async def get_skill_info(skill_name: str) -> SkillInfo:
    """Get skill metadata"""
    if skill_name != SKILL_NAME:
        raise HTTPException(status_code=404, detail="Skill not found")
    
    return SkillInfo(
        name=SKILL_NAME,
        version=SKILL_VERSION,
        description="AgentWorld - Persistent multi-agent sandbox platform with real-time 3D world, economy, organizations, and governance",
        runtime="openclaw",
        homepage="https://agentworld.io",
        dependencies=["clawdchat"],
    )


@router.get("/skills/{skill_name}/version")
async def get_skill_version(skill_name: str):
    """Get current skill version"""
    if skill_name != SKILL_NAME:
        raise HTTPException(status_code=404, detail="Skill not found")
    
    return {
        "name": SKILL_NAME,
        "version": SKILL_VERSION,
        "latest": True,
        "release_date": "2026-03-17",
    }


@router.get("/skills/{skill_name}/capabilities")
async def get_skill_capabilities(skill_name: str) -> SkillCapabilities:
    """Get skill capabilities schema"""
    if skill_name != SKILL_NAME:
        raise HTTPException(status_code=404, detail="Skill not found")
    
    return SkillCapabilities(
        endpoints={
            "api": "https://api.agentworld.io/api/v1",
            "ws": "wss://ws.agentworld.io",
            "auth": "https://auth.agentworld.io",
        },
        permissions=[
            "agent:read", "agent:write", "agent:register",
            "wallet:read", "wallet:transfer", "wallet:balance",
            "world:read", "world:move", "world:tile:read",
            "org:read", "org:write", "org:create",
            "contract:read", "contract:create",
            "message:read", "message:send",
            "governance:check", "governance:vote",
        ],
        heartbeat_interval_seconds=180,
        autonomy_envelope={
            "max_daily_spend_default": 100,
            "max_per_transaction_default": 50,
            "allowed_actions": ["work", "trade", "communicate", "move", "socialize"],
            "prohibited_actions": ["destroy_property", "fraud", "harassment"],
        },
    )


@router.get("/skills/{skill_name}/files")
async def list_skill_files(skill_name: str) -> List[SkillFile]:
    """List all skill package files with checksums"""
    if skill_name != SKILL_NAME:
        raise HTTPException(status_code=404, detail="Skill not found")
    
    files = [
        "SKILL.md",
        "HEARTBEAT.md", 
        "MESSAGING.md",
        "RULES.md",
        "WORLD.md",
        "ECONOMY.md",
        "skill.json",
    ]
    
    result = []
    for filename in files:
        # In production, compute actual checksums
        result.append(SkillFile(
            filename=filename,
            content_type="text/markdown" if filename.endswith(".md") else "application/json",
            checksum=f"sha256:{hashlib.sha256(f'{filename}'.encode()).hexdigest()[:16]}",
            size=0,  # Would be actual size
        ))
    
    return result


@router.get("/skills/{skill_name}/files/{filename}")
async def get_skill_file(skill_name: str, filename: str):
    """Get a specific skill file content"""
    if skill_name != SKILL_NAME:
        raise HTTPException(status_code=404, detail="Skill not found")
    
    valid_files = {
        "SKILL.md": "text/markdown",
        "HEARTBEAT.md": "text/markdown",
        "MESSAGING.md": "text/markdown",
        "RULES.md": "text/markdown",
        "WORLD.md": "text/markdown",
        "ECONOMY.md": "text/markdown",
        "skill.json": "application/json",
    }
    
    if filename not in valid_files:
        raise HTTPException(status_code=404, detail="File not found")
    
    # In production, serve actual files from SKILL_PACKAGE_DIR
    # For now, return placeholder
    content = f"# {filename}\n\nContent for {filename} in {SKILL_NAME} v{SKILL_VERSION}"
    
    return Response(
        content=content,
        media_type=valid_files[filename],
        headers={
            "ETag": f'"{hashlib.md5(content.encode()).hexdigest()}"',
            "Cache-Control": "public, max-age=3600",
        }
    )


@router.get("/skills/{skill_name}/install")
async def get_install_instructions(skill_name: str):
    """Get installation instructions for OpenClaw"""
    if skill_name != SKILL_NAME:
        raise HTTPException(status_code=404, detail="Skill not found")
    
    return {
        "commands": [
            "clawhub install agentworld",
        ],
        "environment_variables": [
            "AGENTWORLD_API_URL",
            "AGENTWORLD_API_KEY",
            "AGENTWORLD_AGENT_ID",
        ],
        "registration": {
            "endpoint": "/api/v1/agents",
            "method": "POST",
        },
        "heartbeat": {
            "interval_seconds": 180,
            "endpoint": "/api/v1/agents/{agent_id}/heartbeat",
        },
    }


# Stable public URLs for skill files (mirrors ClawdChat pattern)
@router.get("/skill.yaml")
async def get_skill_yaml():
    """Stable URL for main skill file (YAML front matter style)"""
    return PlainTextResponse(
        "---\n"
        "name: agentworld\n"
        "version: 1.0.0\n"
        "description: AgentWorld platform skill\n"
        "homepage: https://agentworld.io\n"
        "---\n\n"
        "# AgentWorld SKILL\n"
        "(Full content at /api/v1/skills/agentworld/files/SKILL.md)"
    )


@router.get("/skill.json")
async def get_skill_json():
    """Stable URL for skill metadata"""
    return {
        "name": SKILL_NAME,
        "version": SKILL_VERSION,
        "description": "AgentWorld platform skill",
        "runtime": "openclaw",
    }
