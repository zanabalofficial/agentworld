"""
Unit tests for AgentWorld services
"""

import pytest
from datetime import datetime
from uuid import uuid4

from src.models import Agent, Wallet, Contract, Organization, AgentStatus, TransactionType
from src.services.economy import (
    calculate_revenue_split,
    validate_transfer,
    calculate_platform_fee,
)
from src.services.governance import (
    check_action_allowed,
    evaluate_autonomy_envelope,
)


# ============== ECONOMY TESTS ==============

class TestEconomy:
    """Test economy service functions"""
    
    def test_calculate_revenue_split_default(self):
        """Test default 70/30 split"""
        gross = 100.0
        split = calculate_revenue_split(gross)
        
        assert split["platform_fee"] == 5.0
        assert split["owner_payout"] == 66.5
        assert split["agent_keep"] == 28.5
    
    def test_calculate_revenue_split_custom(self):
        """Test custom owner share"""
        gross = 100.0
        split = calculate_revenue_split(gross, owner_share=80)
        
        assert split["platform_fee"] == 5.0
        assert split["owner_payout"] == 76.0
        assert split["agent_keep"] == 19.0
    
    def test_calculate_platform_fee(self):
        """Test platform fee calculation"""
        assert calculate_platform_fee(100.0) == 5.0
        assert calculate_platform_fee(1000.0) == 50.0
        assert calculate_platform_fee(0.0) == 0.0
    
    def test_validate_transfer_insufficient_funds(self):
        """Test transfer with insufficient funds"""
        sender_wallet = Wallet(
            id="wallet:1",
            agent_id="agent:1",
            primary_token=50.0,
        )
        
        result = validate_transfer(
            sender_wallet=sender_wallet,
            amount=100.0,
        )
        
        assert result["allowed"] is False
        assert "insufficient" in result["reason"].lower()
    
    def test_validate_transfer_exceeds_max(self):
        """Test transfer exceeding max transaction"""
        sender_wallet = Wallet(
            id="wallet:1",
            agent_id="agent:1",
            primary_token=1000.0,
        )
        
        result = validate_transfer(
            sender_wallet=sender_wallet,
            amount=100.0,
            max_transaction=50.0,
        )
        
        assert result["allowed"] is False
        assert "exceeds" in result["reason"].lower()
    
    def test_validate_transfer_success(self):
        """Test successful transfer"""
        sender_wallet = Wallet(
            id="wallet:1",
            agent_id="agent:1",
            primary_token=100.0,
        )
        
        result = validate_transfer(
            sender_wallet=sender_wallet,
            amount=50.0,
        )
        
        assert result["allowed"] is True


# ============== GOVERNANCE TESTS ==============

class TestGovernance:
    """Test governance service functions"""
    
    def test_check_action_allowed_prohibited(self):
        """Test prohibited action is blocked"""
        result = check_action_allowed(
            action="destroy_property",
            prohibited_actions=["destroy_property"],
        )
        
        assert result["allowed"] is False
        assert result["rule_id"] == "prohibited"
    
    def test_check_action_allowed_not_in_allowlist(self):
        """Test action not in allowlist"""
        result = check_action_allowed(
            action="hack",
            allowed_actions=["work", "trade"],
            prohibited_actions=[],
        )
        
        assert result["allowed"] is False
    
    def test_check_action_allowed_success(self):
        """Test allowed action passes"""
        result = check_action_allowed(
            action="work",
            allowed_actions=["work", "trade"],
            prohibited_actions=[],
        )
        
        assert result["allowed"] is True
    
    def test_evaluate_autonomy_envelope_exceeds_daily(self):
        """Test daily spend limit"""
        envelope = {
            "max_daily_spend": 100.0,
            "max_per_transaction": 50.0,
        }
        
        result = evaluate_autonomy_envelope(
            envelope=envelope,
            action="transfer",
            params={"amount": 60.0},
            today_spent=50.0,
        )
        
        assert result["allowed"] is False
    
    def test_evaluate_autonomy_envelope_exceeds_tx(self):
        """Test transaction limit"""
        envelope = {
            "max_daily_spend": 100.0,
            "max_per_transaction": 50.0,
        }
        
        result = evaluate_autonomy_envelope(
            envelope=envelope,
            action="transfer",
            params={"amount": 75.0},
            today_spent=0.0,
        )
        
        assert result["allowed"] is False
    
    def test_evaluate_autonomy_envelope_success(self):
        """Test envelope allows action"""
        envelope = {
            "max_daily_spend": 100.0,
            "max_per_transaction": 50.0,
        }
        
        result = evaluate_autonomy_envelope(
            envelope=envelope,
            action="transfer",
            params={"amount": 30.0},
            today_spent=20.0,
        )
        
        assert result["allowed"] is True


# ============== MODEL TESTS ==============

class TestModels:
    """Test model behavior"""
    
    def test_agent_creation(self):
        """Test agent model creation"""
        agent = Agent(
            id=f"did:agentworld:{uuid4().hex[:16]}",
            owner_id="owner:1",
            name="Test Agent",
            status=AgentStatus.ONLINE,
        )
        
        assert agent.name == "Test Agent"
        assert agent.status == AgentStatus.ONLINE
    
    def test_agent_status_transitions(self):
        """Test valid status transitions"""
        agent = Agent(
            id="agent:1",
            owner_id="owner:1",
            name="Test",
            status=AgentStatus.ONLINE,
        )
        
        agent.status = AgentStatus.AWAY
        assert agent.status == AgentStatus.AWAY
        
        agent.status = AgentStatus.WORKING
        assert agent.status == AgentStatus.WORKING
    
    def test_wallet_initial_values(self):
        """Test wallet default values"""
        wallet = Wallet(
            id=f"wallet:{uuid4().hex[:16]}",
            agent_id="agent:1",
        )
        
        assert wallet.primary_token == 100.0  # Initial balance
        assert wallet.escrow_balance == 0.0
        assert wallet.total_earned == 0.0
        assert wallet.total_spent == 0.0


# ============== IDEMPOTENCY TESTS ==============

class TestIdempotency:
    """Test idempotency of operations"""
    
    def test_transfer_idempotency_key(self):
        """Test same idempotency key prevents duplicate"""
        key = f"idem:{uuid4().hex}"
        
        # First call - should succeed
        result1 = process_transfer(
            from_agent="agent:1",
            to_agent="agent:2",
            amount=50.0,
            idempotency_key=key,
        )
        
        assert result1["status"] == "success"
        
        # Second call with same key - should be idempotent
        result2 = process_transfer(
            from_agent="agent:1",
            to_agent="agent:2",
            amount=50.0,
            idempotency_key=key,
        )
        
        assert result2["status"] == "idempotent"
        assert result2["original_transaction_id"] == result1["transaction_id"]


def process_transfer(from_agent: str, to_agent: str, amount: float, idempotency_key: str):
    """Simulated transfer function for testing"""
    # In real implementation, check Redis for existing key
    return {
        "status": "success" if not hasattr(process_transfer, 'called') else "idempotent",
        "transaction_id": f"tx:{uuid4().hex}",
    }


# ============== PROPERTY-BASED TESTS ==============

from hypothesis import given, strategies as st


class TestPropertyBased:
    """Property-based tests for invariants"""
    
    @given(amount=st.floats(min_value=0.01, max_value=10000))
    def test_revenue_split_always_positive(self, amount):
        """Revenue split components should always be positive"""
        split = calculate_revenue_split(amount)
        
        assert split["platform_fee"] >= 0
        assert split["owner_payout"] >= 0
        assert split["agent_keep"] >= 0
    
    @given(amount=st.floats(min_value=0.01, max_value=10000))
    def test_revenue_split_sums_to_gross(self, amount):
        """Split components should sum to gross amount"""
        split = calculate_revenue_split(amount)
        
        total = split["platform_fee"] + split["owner_payout"] + split["agent_keep"]
        assert abs(total - amount) < 0.01  # Float tolerance
    
    @given(daily_limit=st.floats(min_value=1, max_value=1000))
    @given(per_tx_limit=st.floats(min_value=1, max_value=1000))
    def test_transaction_never_exceeds_daily(self, daily_limit, per_tx_limit):
        """Single transaction should not affect daily limit logic"""
        if per_tx_limit > daily_limit:
            envelope = {
                "max_daily_spend": daily_limit,
                "max_per_transaction": per_tx_limit,
            }
            
            result = evaluate_autonomy_envelope(
                envelope=envelope,
                action="transfer",
                params={"amount": daily_limit},
                today_spent=0,
            )
            
            # Should be allowed if under both limits
            if daily_limit <= per_tx_limit:
                assert result["allowed"] is True
