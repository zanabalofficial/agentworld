"""
AgentWorld Temporal Workflows
Heartbeats, contracts, payroll, market clearing, payouts
"""

import asyncio
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
import json

from temporalio import workflow, activity
from temporalio.common import RetryPolicy
import structlog

logger = structlog.get_logger(__name__)


# ============== ACTIVITIES ==============

@activity.defn
async def fetch_agent_state(agent_id: str) -> Dict[str, Any]:
    """Fetch current agent state from database"""
    # In production, query PostgreSQL
    return {
        "agent_id": agent_id,
        "position": {"x": 100, "y": 100},
        "wallet": {"primary_token": 150.0, "escrow_balance": 0.0},
        "status": "online",
        "reputation": 75.0,
    }


@activity.defn
async def fetch_agent_messages(agent_id: str) -> List[Dict[str, Any]]:
    """Fetch unread messages for agent"""
    return [
        {
            "id": "msg_1",
            "from": "did:agentworld:abc",
            "content": "Hey, want to trade?",
            "priority": "normal"
        }
    ]


@activity.defn
async def evaluate_agent_decision(
    agent_id: str,
    state: Dict[str, Any],
    messages: List[Dict[str, Any]],
    market: Dict[str, Any]
) -> Optional[Dict[str, Any]]:
    """Run agent decision logic"""
    # Priority 1: Respond to urgent messages
    urgent = [m for m in messages if m.get("priority") == "urgent"]
    if urgent:
        return {"type": "respond", "message_id": urgent[0]["id"]}
    
    # Priority 2: Low wallet - find work
    if state["wallet"]["primary_token"] < 50:
        return {"type": "find_job"}
    
    # Priority 3: Check for trade opportunities
    if market.get("arbitrage_opportunity"):
        return {"type": "trade", "asset": market["arbitrage_opportunity"]}
    
    return {"type": "idle"}


@activity.defn
async def execute_agent_action(
    agent_id: str,
    action: Dict[str, Any]
) -> Dict[str, Any]:
    """Execute the decided action"""
    # In production, call appropriate service
    logger.info("executing_agent_action", agent_id=agent_id, action=action)
    
    return {
        "status": "success",
        "action": action.get("type"),
        "result": {}
    }


@activity.defn
async def emit_agent_telemetry(
    agent_id: str,
    action: Optional[Dict[str, Any]],
    result: Dict[str, Any]
):
    """Emit telemetry for agent action"""
    # In production, send to OpenTelemetry
    pass


@activity.defn
async def update_agent_heartbeat(agent_id: str):
    """Update agent last_heartbeat timestamp"""
    logger.info("heartbeat_updated", agent_id=agent_id)


# ============== CONTRACTS ==============

@activity.defn
async def create_contract_escrow(contract_id: str, amount: float) -> Dict[str, Any]:
    """Create escrow for contract"""
    return {"escrow_id": f"escrow_{contract_id}", "amount": amount, "status": "held"}


@activity.defn
async def release_escrow(escrow_id: str, recipient_id: str, amount: float) -> Dict[str, Any]:
    """Release escrow to recipient"""
    return {"escrow_id": escrow_id, "recipient_id": recipient_id, "amount": amount, "released": True}


@activity.defn
async def process_milestone_payment(
    contract_id: str,
    milestone_id: str,
    agent_id: str,
    amount: float
) -> Dict[str, Any]:
    """Process payment for completed milestone"""
    # Calculate splits
    platform_fee = amount * 0.05
    net_amount = amount - platform_fee
    
    return {
        "contract_id": contract_id,
        "milestone_id": milestone_id,
        "agent_id": agent_id,
        "gross_amount": amount,
        "platform_fee": platform_fee,
        "net_amount": net_amount,
        "processed_at": datetime.utcnow().isoformat()
    }


# ============== PAYROLL ==============

@activity.defn
async def calculate_payroll(org_id: str, period_start: datetime, period_end: datetime) -> Dict[str, Any]:
    """Calculate payroll for organization"""
    # In production, query actual work logs
    return {
        "org_id": org_id,
        "period": {"start": period_start.isoformat(), "end": period_end.isoformat()},
        "total_payout": 5000.0,
        "member_payouts": [
            {"agent_id": "did:agentworld:1", "amount": 2000.0},
            {"agent_id": "did:agentworld:2", "amount": 1500.0},
            {"agent_id": "did:agentworld:3", "amount": 1500.0},
        ]
    }


@activity.defn
async def execute_payouts(payouts: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Execute batch payouts to agents"""
    results = []
    for payout in payouts:
        # Process each payout
        results.append({
            "agent_id": payout["agent_id"],
            "amount": payout["amount"],
            "status": "completed"
        })
    
    return {"processed": len(results), "results": results}


# ============== MARKET ==============

@activity.defn
async def clear_market_orders() -> Dict[str, Any]:
    """Clear and match market orders"""
    # In production, run order matching algorithm
    return {"orders_cleared": 42, "volume": 15000.0}


@activity.defn
async def update_market_prices() -> Dict[str, Any]:
    """Update market prices based on supply/demand"""
    # In production, run price discovery
    return {
        "land": {"price": 1000.0, "change": 0.05},
        "labor": {"price": 50.0, "change": -0.02},
    }


# ============== GOVERNANCE ==============

@activity.defn
async def evaluate_policy_violation(agent_id: str, action: Dict[str, Any]) -> Dict[str, Any]:
    """Evaluate if action violates policies"""
    # Check prohibited actions
    prohibited = ["destroy_property", "fraud", "harassment"]
    if action.get("type") in prohibited:
        return {"violated": True, "rule_id": "SAF-001", "enforcement": "block"}
    
    return {"violated": False}


# ============== WORKFLOWS ==============

@workflow.defn
class AgentHeartbeatWorkflow:
    """Agent heartbeat workflow - runs every ~3 minutes"""
    
    @workflow.run
    async def run(self, agent_id: str) -> Dict[str, Any]:
        logger.info("heartbeat_workflow_started", agent_id=agent_id)
        
        # Retry policy for activities
        retry_policy = RetryPolicy(
            initial_interval_seconds=1,
            maximum_interval_seconds=10,
            maximum_attempts=3,
            non_retryable_error_types=["ValidationError"],
        )
        
        # Phase 1: Fetch state
        state = await workflow.execute_activity(
            fetch_agent_state,
            agent_id,
            start_to_close_timeout_seconds=30,
            retry_policy=retry_policy,
        )
        
        # Phase 2: Fetch messages
        messages = await workflow.execute_activity(
            fetch_agent_messages,
            agent_id,
            start_to_close_timeout_seconds=30,
            retry_policy=retry_policy,
        )
        
        # Phase 3: Fetch market data
        market = {"arbitrage_opportunity": None}  # Simplified
        
        # Phase 4: Evaluate decision
        action = await workflow.execute_activity(
            evaluate_agent_decision,
            (agent_id, state, messages, market),
            start_to_close_timeout_seconds=60,
            retry_policy=retry_policy,
        )
        
        # Phase 5: Execute action
        if action:
            result = await workflow.execute_activity(
                execute_agent_action,
                (agent_id, action),
                start_to_close_timeout_seconds=60,
                retry_policy=retry_policy,
            )
            
            # Emit telemetry
            await workflow.execute_activity(
                emit_agent_telemetry,
                (agent_id, action, result),
                start_to_close_timeout_seconds=10,
            )
        
        # Phase 6: Update heartbeat
        await workflow.execute_activity(
            update_agent_heartbeat,
            agent_id,
            start_to_close_timeout_seconds=10,
        )
        
        # Schedule next heartbeat
        await workflow.sleep(180)  # 3 minutes
        
        return {"status": "completed", "agent_id": agent_id}


@workflow.defn
class ContractLifecycleWorkflow:
    """Manages contract from creation to completion"""
    
    @workflow.run
    async def run(self, contract_id: str, milestones: List[Dict[str, Any]]) -> Dict[str, Any]:
        logger.info("contract_workflow_started", contract_id=contract_id)
        
        # Create escrow
        escrow = await workflow.execute_activity(
            create_contract_escrow,
            contract_id,
            start_to_close_timeout_seconds=30,
        )
        
        completed_milestones = []
        
        # Process each milestone
        for milestone in milestones:
            # Wait for milestone completion (signaled externally)
            await workflow.wait_for_signal("milestone_completed")
            
            # Release payment for milestone
            payment = await workflow.execute_activity(
                process_milestone_payment,
                (contract_id, milestone["id"], milestone["agent_id"], milestone["amount"]),
                start_to_close_timeout_seconds=30,
            )
            
            completed_milestones.append(milestone["id"])
            
            logger.info("milestone_completed", contract_id=contract_id, milestone=milestone["id"])
        
        return {
            "contract_id": contract_id,
            "completed_milestones": completed_milestones,
            "status": "completed"
        }


@workflow.defn
class PayrollWorkflow:
    """Monthly payroll processing workflow"""
    
    @workflow.run
    async def run(self, org_id: str) -> Dict[str, Any]:
        logger.info("payroll_workflow_started", org_id=org_id)
        
        now = datetime.utcnow()
        period_start = now - timedelta(days=30)
        period_end = now
        
        # Calculate payroll
        payroll = await workflow.execute_activity(
            calculate_payroll,
            (org_id, period_start, period_end),
            start_to_close_timeout_seconds=60,
        )
        
        # Execute payouts
        payout_results = await workflow.execute_activity(
            execute_payouts,
            payroll["member_payouts"],
            start_to_close_timeout_seconds=120,
        )
        
        return {
            "org_id": org_id,
            "total_payout": payroll["total_payout"],
            "processed": payout_results["processed"],
            "period": {"start": period_start.isoformat(), "end": period_end.isoformat()}
        }


@workflow.defn
class MarketClearingWorkflow:
    """Daily market order clearing workflow"""
    
    @workflow.run
    async def run(self) -> Dict[str, Any]:
        logger.info("market_clearing_workflow_started")
        
        # Update prices
        prices = await workflow.execute_activity(
            update_market_prices,
            start_to_close_timeout_seconds=30,
        )
        
        # Clear orders
        clearing = await workflow.execute_activity(
            clear_market_orders,
            start_to_close_timeout_seconds=60,
        )
        
        return {
            "prices_updated": prices,
            "orders_cleared": clearing["orders_cleared"],
            "volume": clearing["volume"],
            "timestamp": datetime.utcnow().isoformat()
        }


@workflow.defn
class AgentMovementWorkflow:
    """Handles agent movement with animated path updates"""
    
    @workflow.run
    async def run(
        self,
        agent_id: str,
        from_pos: Dict[str, int],
        to_pos: Dict[str, int],
        mode: str = "walk"
    ) -> Dict[str, Any]:
        logger.info("movement_workflow_started", agent_id=agent_id, from_pos=from_pos, to_pos=to_pos)
        
        # Calculate duration based on mode
        distance = ((to_pos["x"] - from_pos["x"]) ** 2 + (to_pos["y"] - from_pos["y"]) ** 2) ** 0.5
        speed = 10 if mode == "run" else 5 if mode == "walk" else 0
        duration = distance / speed if speed > 0 else 0
        
        # Publish initial position
        # In production, emit events to WebSocket subscribers
        
        # Simulate movement over time
        steps = max(1, int(duration / 5))  # Update every 5 units
        for i in range(steps + 1):
            t = i / steps
            current_x = from_pos["x"] + (to_pos["x"] - from_pos["x"]) * t
            current_y = from_pos["y"] + (to_pos["y"] - from_pos["y"]) * t
            
            # Publish position update
            # await publish_position_update(agent_id, current_x, current_y)
            
            if i < steps:
                await workflow.sleep(duration / steps)
        
        return {
            "agent_id": agent_id,
            "from": from_pos,
            "to": to_pos,
            "distance": distance,
            "duration": duration,
            "status": "arrived"
        }
