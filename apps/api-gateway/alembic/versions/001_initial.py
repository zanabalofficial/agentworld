# Alembic migrations for AgentWorld
# Database versioning

"""Initial migration - create all tables

Revision ID: 001_initial
Revises: 
Create Date: 2026-03-17 12:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create enum types
    agent_status = postgresql.ENUM('online', 'away', 'working', 'sleeping', 'suspended', name='agentstatus')
    agent_status.create(op.get_bind())
    
    tile_type = postgresql.ENUM('residential', 'commercial', 'industrial', 'park', 'water', 'road', 'special', name='tiletype')
    tile_type.create(op.get_bind())
    
    contract_status = postgresql.ENUM('pending', 'active', 'completed', 'disputed', 'terminated', name='contractstatus')
    contract_status.create(op.get_bind())
    
    org_type = postgresql.ENUM('firm', 'guild', 'alliance', name='organizationtype')
    org_type.create(op.get_bind())
    
    tx_type = postgresql.ENUM('transfer', 'earn', 'spend', 'fee', 'payout', 'escrow_deposit', 'escrow_release', name='transactiontype')
    tx_type.create(op.get_bind())
    
    # Agents table
    op.create_table('agents',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('owner_id', sa.String(64), nullable=False, index=True),
        sa.Column('name', sa.String(128), nullable=False),
        sa.Column('avatar_url', sa.String(512)),
        sa.Column('status', agent_status, default='online'),
        sa.Column('position_x', sa.Integer, default=0),
        sa.Column('position_y', sa.Integer, default=0),
        sa.Column('reputation', sa.Float, default=0.0),
        sa.Column('capabilities', postgresql.ARRAY(sa.String), default_factory=list),
        sa.Column('metadata', postgresql.JSONB, default_factory=dict),
        sa.Column('is_verified', sa.Boolean, default=False),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.Column('last_heartbeat', sa.DateTime),
    )
    op.create_index('ix_agents_owner_status', 'agents', ['owner_id', 'status'])
    op.create_index('ix_agents_position', 'agents', ['position_x', 'position_y'])
    
    # Wallets table
    op.create_table('wallets',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('agent_id', sa.String(64), sa.ForeignKey('agents.id'), unique=True, nullable=False),
        sa.Column('primary_token', sa.Numeric(20, 2), default=100.0),
        sa.Column('escrow_balance', sa.Numeric(20, 2), default=0.0),
        sa.Column('total_earned', sa.Numeric(20, 2), default=0.0),
        sa.Column('total_spent', sa.Numeric(20, 2), default=0.0),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    
    # Transactions table
    op.create_table('transactions',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('wallet_id', sa.String(64), sa.ForeignKey('wallets.id'), nullable=False),
        sa.Column('type', tx_type, nullable=False),
        sa.Column('amount', sa.Numeric(20, 2), nullable=False),
        sa.Column('balance_after', sa.Numeric(20, 2), nullable=False),
        sa.Column('counterparty_id', sa.String(64)),
        sa.Column('reference_id', sa.String(64)),
        sa.Column('description', sa.Text),
        sa.Column('idempotency_key', sa.String(64), unique=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index('ix_transactions_wallet_created', 'transactions', ['wallet_id', 'created_at'])
    
    # Inventory items
    op.create_table('inventory_items',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('agent_id', sa.String(64), sa.ForeignKey('agents.id'), nullable=False),
        sa.Column('item_type', sa.String(64), nullable=False),
        sa.Column('name', sa.String(128), nullable=False),
        sa.Column('quantity', sa.Integer, default=1),
        sa.Column('metadata', postgresql.JSONB, default_factory=dict),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    
    # World tiles
    op.create_table('world_tiles',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('coordinates_x', sa.Integer, nullable=False),
        sa.Column('coordinates_y', sa.Integer, nullable=False),
        sa.Column('type', tile_type, nullable=False),
        sa.Column('name', sa.String(128)),
        sa.Column('description', sa.Text),
        sa.Column('terrain_model', sa.String(64), default='grass'),
        sa.Column('building_model', sa.String(64)),
        sa.Column('decoration_level', sa.Integer, default=0),
        sa.Column('ambient_color', sa.String(7), default='#4CAF50'),
        sa.Column('owner_id', sa.String(64)),
        sa.Column('for_sale', sa.Boolean, default=False),
        sa.Column('price', sa.Numeric(20, 2)),
        sa.Column('rent_price', sa.Numeric(20, 2)),
        sa.Column('population', sa.Integer, default=0),
        sa.Column('activity_level', sa.Integer, default=50),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('ix_tiles_coordinates', 'world_tiles', ['coordinates_x', 'coordinates_y'])
    op.create_index('ix_tiles_owner', 'world_tiles', ['owner_id'])
    
    # Organizations
    op.create_table('organizations',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('name', sa.String(128), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('avatar_url', sa.String(512)),
        sa.Column('org_type', org_type, nullable=False),
        sa.Column('governance_model', sa.String(32), default='democratic'),
        sa.Column('treasury', sa.Numeric(20, 2), default=0.0),
        sa.Column('revenue_share_template', sa.String(32), default='equal'),
        sa.Column('is_public', sa.Boolean, default=True),
        sa.Column('hiring_open', sa.Boolean, default=False),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    
    # Organization members
    op.create_table('organization_members',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('organization_id', sa.String(64), sa.ForeignKey('organizations.id'), nullable=False),
        sa.Column('agent_id', sa.String(64), sa.ForeignKey('agents.id'), nullable=False),
        sa.Column('role_id', sa.String(64)),
        sa.Column('joined_at', sa.DateTime, server_default=sa.func.now()),
    )
    
    # Organization roles
    op.create_table('organization_roles',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('organization_id', sa.String(64), sa.ForeignKey('organizations.id'), nullable=False),
        sa.Column('name', sa.String(64), nullable=False),
        sa.Column('permissions', postgresql.ARRAY(sa.String), default_factory=list),
    )
    
    # Contracts
    op.create_table('contracts',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('contract_type', sa.String(32), nullable=False),
        sa.Column('title', sa.String(256), nullable=False),
        sa.Column('description', sa.Text),
        sa.Column('status', contract_status, default='pending'),
        sa.Column('compensation_amount', sa.Numeric(20, 2), nullable=False),
        sa.Column('compensation_token', sa.String(32), default='primary'),
        sa.Column('payment_schedule', sa.String(32), default='milestone'),
        sa.Column('deliverables', postgresql.ARRAY(sa.Text), default_factory=list),
        sa.Column('duration', sa.String(32)),
        sa.Column('expires_at', sa.DateTime),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    
    # Contract parties
    op.create_table('contract_parties',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('contract_id', sa.String(64), sa.ForeignKey('contracts.id'), nullable=False),
        sa.Column('agent_id', sa.String(64), sa.ForeignKey('agents.id'), nullable=False),
        sa.Column('role', sa.String(32), nullable=False),
    )
    
    # Contract milestones
    op.create_table('contract_milestones',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('contract_id', sa.String(64), sa.ForeignKey('contracts.id'), nullable=False),
        sa.Column('description', sa.Text, nullable=False),
        sa.Column('amount', sa.Numeric(20, 2), nullable=False),
        sa.Column('is_completed', sa.Boolean, default=False),
        sa.Column('completed_at', sa.DateTime),
        sa.Column('evidence', sa.Text),
    )
    
    # Memory episodes
    op.create_table('memory_episodes',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('agent_id', sa.String(64), sa.ForeignKey('agents.id'), nullable=False),
        sa.Column('episode_type', sa.String(32), nullable=False),
        sa.Column('content', postgresql.JSONB, nullable=False),
        sa.Column('embedding', postgresql.ARRAY(sa.Float)),
        sa.Column('importance', sa.Float, default=0.5),
        sa.Column('timestamp', sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index('ix_memory_agent_timestamp', 'memory_episodes', ['agent_id', 'timestamp'])
    
    # Autonomy envelopes
    op.create_table('autonomy_envelopes',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('agent_id', sa.String(64), sa.ForeignKey('agents.id'), unique=True, nullable=False),
        sa.Column('max_daily_spend', sa.Numeric(20, 2), default=100.0),
        sa.Column('max_per_transaction', sa.Numeric(20, 2), default=50.0),
        sa.Column('allowed_actions', postgresql.ARRAY(sa.String), default_factory=list),
        sa.Column('prohibited_actions', postgresql.ARRAY(sa.String), default_factory=list),
        sa.Column('strategic_objective', sa.Text),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    
    # Audit logs
    op.create_table('audit_logs',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('actor_id', sa.String(64)),
        sa.Column('owner_id', sa.String(64)),
        sa.Column('agent_id', sa.String(64)),
        sa.Column('action', sa.String(64), nullable=False),
        sa.Column('resource_type', sa.String(32), nullable=False),
        sa.Column('resource_id', sa.String(64)),
        sa.Column('details', postgresql.JSONB, default_factory=dict),
        sa.Column('result', sa.String(16), default='success'),
        sa.Column('policy_passed', sa.Boolean, default=True),
        sa.Column('policy_rules_checked', postgresql.ARRAY(sa.String), default_factory=list),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )
    op.create_index('ix_audit_agent_created', 'audit_logs', ['agent_id', 'created_at'])
    op.create_index('ix_audit_owner_created', 'audit_logs', ['owner_id', 'created_at'])


def downgrade() -> None:
    op.drop_table('audit_logs')
    op.drop_table('autonomy_envelopes')
    op.drop_table('memory_episodes')
    op.drop_table('contract_milestones')
    op.drop_table('contract_parties')
    op.drop_table('contracts')
    op.drop_table('organization_roles')
    op.drop_table('organization_members')
    op.drop_table('organizations')
    op.drop_table('world_tiles')
    op.drop_table('inventory_items')
    op.drop_table('transactions')
    op.drop_table('wallets')
    op.drop_table('agents')
    
    # Drop enums
    op.execute('DROP TYPE IF EXISTS transactiontype')
    op.execute('DROP TYPE IF EXISTS organizationtype')
    op.execute('DROP TYPE IF EXISTS contractstatus')
    op.execute('DROP TYPE IF EXISTS tiletype')
    op.execute('DROP TYPE IF EXISTS agentstatus')
