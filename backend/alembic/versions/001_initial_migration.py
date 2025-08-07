"""Initial migration with all models

Revision ID: 001
Revises: 
Create Date: 2025-01-07

"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create user table
    op.create_table('user',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('email', sa.String(length=255), nullable=False),
        sa.Column('username', sa.String(length=100), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('is_superuser', sa.Boolean(), nullable=False),
        sa.Column('last_login', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_user_created_at'), 'user', ['created_at'], unique=False)
    op.create_index(op.f('ix_user_email'), 'user', ['email'], unique=True)
    op.create_index(op.f('ix_user_id'), 'user', ['id'], unique=False)
    op.create_index(op.f('ix_user_is_active'), 'user', ['is_active'], unique=False)
    op.create_index(op.f('ix_user_updated_at'), 'user', ['updated_at'], unique=False)
    op.create_index(op.f('ix_user_username'), 'user', ['username'], unique=True)

    # Create apikey table
    op.create_table('apikey',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('exchange', sa.Enum('BYBIT', 'BYBIT_TESTNET', 'BINANCE', 'BINANCE_TESTNET', name='exchangetype'), nullable=False),
        sa.Column('api_key_encrypted', sa.String(length=500), nullable=False),
        sa.Column('api_secret_encrypted', sa.String(length=500), nullable=False),
        sa.Column('passphrase_encrypted', sa.String(length=500), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False),
        sa.Column('is_testnet', sa.Boolean(), nullable=False),
        sa.Column('permissions', sa.JSON(), nullable=False),
        sa.Column('last_used', sa.String(length=255), nullable=True),
        sa.Column('metadata', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('user_id', 'exchange', 'name', name='_user_exchange_name_uc')
    )
    op.create_index(op.f('ix_apikey_created_at'), 'apikey', ['created_at'], unique=False)
    op.create_index(op.f('ix_apikey_exchange'), 'apikey', ['exchange'], unique=False)
    op.create_index(op.f('ix_apikey_id'), 'apikey', ['id'], unique=False)
    op.create_index(op.f('ix_apikey_is_active'), 'apikey', ['is_active'], unique=False)
    op.create_index(op.f('ix_apikey_updated_at'), 'apikey', ['updated_at'], unique=False)
    op.create_index(op.f('ix_apikey_user_id'), 'apikey', ['user_id'], unique=False)

    # Create bot table
    op.create_table('bot',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('status', sa.Enum('ACTIVE', 'PAUSED', 'STOPPED', 'ERROR', 'INITIALIZING', 'MAINTENANCE', name='botstatus'), nullable=False),
        sa.Column('exchange', sa.String(length=50), nullable=False),
        sa.Column('strategy_config', sa.JSON(), nullable=False),
        sa.Column('risk_config', sa.JSON(), nullable=False),
        sa.Column('last_run', sa.DateTime(timezone=True), nullable=True),
        sa.Column('next_run', sa.DateTime(timezone=True), nullable=True),
        sa.Column('performance_metrics', sa.JSON(), nullable=False),
        sa.Column('error_log', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['user.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_bot_created_at'), 'bot', ['created_at'], unique=False)
    op.create_index(op.f('ix_bot_id'), 'bot', ['id'], unique=False)
    op.create_index(op.f('ix_bot_status'), 'bot', ['status'], unique=False)
    op.create_index(op.f('ix_bot_updated_at'), 'bot', ['updated_at'], unique=False)
    op.create_index(op.f('ix_bot_user_id'), 'bot', ['user_id'], unique=False)

    # Create botstrategy table
    op.create_table('botstrategy',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('bot_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('description', sa.String(length=500), nullable=True),
        sa.Column('version', sa.String(length=20), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.Column('time_windows', sa.JSON(), nullable=False),
        sa.Column('dip_percentages', sa.JSON(), nullable=False),
        sa.Column('order_settings', sa.JSON(), nullable=False),
        sa.Column('risk_settings', sa.JSON(), nullable=False),
        sa.Column('max_position_size', sa.JSON(), nullable=False),
        sa.Column('position_sizing_method', sa.String(length=50), nullable=False),
        sa.Column('max_daily_trades', sa.JSON(), nullable=False),
        sa.Column('trading_hours', sa.JSON(), nullable=True),
        sa.Column('stop_loss_percentage', sa.JSON(), nullable=False),
        sa.Column('take_profit_percentage', sa.JSON(), nullable=False),
        sa.Column('use_trailing_stop', sa.Boolean(), nullable=False),
        sa.Column('trailing_stop_distance', sa.JSON(), nullable=True),
        sa.Column('market_filters', sa.JSON(), nullable=True),
        sa.Column('indicators_config', sa.JSON(), nullable=True),
        sa.Column('backtest_results', sa.JSON(), nullable=True),
        sa.Column('performance_metrics', sa.JSON(), nullable=True),
        sa.Column('metadata', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint('max_daily_trades > 0', name='check_positive_daily_trades'),
        sa.CheckConstraint('max_position_size > 0', name='check_positive_position_size'),
        sa.CheckConstraint('stop_loss_percentage >= 0 AND stop_loss_percentage <= 100', name='check_valid_stop_loss'),
        sa.CheckConstraint('take_profit_percentage >= 0', name='check_non_negative_take_profit'),
        sa.ForeignKeyConstraint(['bot_id'], ['bot.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_botstrategy_active'), 'botstrategy', ['active'], unique=False)
    op.create_index(op.f('ix_botstrategy_bot_id'), 'botstrategy', ['bot_id'], unique=False)
    op.create_index(op.f('ix_botstrategy_created_at'), 'botstrategy', ['created_at'], unique=False)
    op.create_index(op.f('ix_botstrategy_id'), 'botstrategy', ['id'], unique=False)
    op.create_index(op.f('ix_botstrategy_updated_at'), 'botstrategy', ['updated_at'], unique=False)

    # Create trade table
    op.create_table('trade',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('bot_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('exchange_order_id', sa.String(length=100), nullable=True),
        sa.Column('symbol', sa.String(length=20), nullable=False),
        sa.Column('side', sa.Enum('BUY', 'SELL', name='orderside'), nullable=False),
        sa.Column('order_type', sa.Enum('MARKET', 'LIMIT', 'STOP_LOSS', 'TAKE_PROFIT', 'STOP_LOSS_LIMIT', 'TAKE_PROFIT_LIMIT', name='ordertype'), nullable=False),
        sa.Column('status', sa.Enum('PENDING', 'SUBMITTED', 'PARTIALLY_FILLED', 'FILLED', 'CANCELLED', 'REJECTED', 'EXPIRED', 'FAILED', name='orderstatus'), nullable=False),
        sa.Column('quantity', sa.Float(), nullable=False),
        sa.Column('executed_quantity', sa.Float(), nullable=False),
        sa.Column('price', sa.Float(), nullable=True),
        sa.Column('executed_price', sa.Float(), nullable=True),
        sa.Column('average_price', sa.Float(), nullable=True),
        sa.Column('submitted_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('executed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('pnl', sa.Float(), nullable=True),
        sa.Column('pnl_percentage', sa.Float(), nullable=True),
        sa.Column('fees', sa.Float(), nullable=False),
        sa.Column('fee_currency', sa.String(length=10), nullable=True),
        sa.Column('metadata', sa.JSON(), nullable=True),
        sa.Column('error_message', sa.String(length=500), nullable=True),
        sa.Column('trigger_reason', sa.String(length=200), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint('executed_price >= 0', name='check_non_negative_executed_price'),
        sa.CheckConstraint('fees >= 0', name='check_non_negative_fees'),
        sa.CheckConstraint('price >= 0', name='check_non_negative_price'),
        sa.CheckConstraint('quantity > 0', name='check_positive_quantity'),
        sa.ForeignKeyConstraint(['bot_id'], ['bot.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_trade_bot_id'), 'trade', ['bot_id'], unique=False)
    op.create_index(op.f('ix_trade_created_at'), 'trade', ['created_at'], unique=False)
    op.create_index(op.f('ix_trade_exchange_order_id'), 'trade', ['exchange_order_id'], unique=False)
    op.create_index(op.f('ix_trade_executed_at'), 'trade', ['executed_at'], unique=False)
    op.create_index(op.f('ix_trade_id'), 'trade', ['id'], unique=False)
    op.create_index(op.f('ix_trade_side'), 'trade', ['side'], unique=False)
    op.create_index(op.f('ix_trade_status'), 'trade', ['status'], unique=False)
    op.create_index(op.f('ix_trade_symbol'), 'trade', ['symbol'], unique=False)
    op.create_index(op.f('ix_trade_updated_at'), 'trade', ['updated_at'], unique=False)

    # Create dipevent table
    op.create_table('dipevent',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('bot_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('trade_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('symbol', sa.String(length=20), nullable=False),
        sa.Column('detected_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('time_window', sa.Integer(), nullable=False),
        sa.Column('time_window_type', sa.String(length=20), nullable=True),
        sa.Column('percentage_drop', sa.Float(), nullable=False),
        sa.Column('price_at_detection', sa.Float(), nullable=False),
        sa.Column('price_before_dip', sa.Float(), nullable=False),
        sa.Column('lowest_price', sa.Float(), nullable=True),
        sa.Column('recovery_price', sa.Float(), nullable=True),
        sa.Column('volume', sa.Float(), nullable=False),
        sa.Column('volume_change', sa.Float(), nullable=True),
        sa.Column('triggered', sa.Boolean(), nullable=False),
        sa.Column('trigger_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('trigger_reason', sa.String(length=200), nullable=True),
        sa.Column('skip_reason', sa.String(length=200), nullable=True),
        sa.Column('market_conditions', sa.JSON(), nullable=True),
        sa.Column('technical_indicators', sa.JSON(), nullable=True),
        sa.Column('recovered', sa.Boolean(), nullable=False),
        sa.Column('recovery_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('recovery_percentage', sa.Float(), nullable=True),
        sa.Column('metadata', sa.JSON(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint('percentage_drop > 0 AND percentage_drop <= 100', name='check_valid_percentage'),
        sa.CheckConstraint('price_at_detection > 0', name='check_positive_price'),
        sa.CheckConstraint('time_window > 0', name='check_positive_time_window'),
        sa.CheckConstraint('volume >= 0', name='check_non_negative_volume'),
        sa.ForeignKeyConstraint(['bot_id'], ['bot.id'], ),
        sa.ForeignKeyConstraint(['trade_id'], ['trade.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_dipevent_bot_id'), 'dipevent', ['bot_id'], unique=False)
    op.create_index(op.f('ix_dipevent_created_at'), 'dipevent', ['created_at'], unique=False)
    op.create_index(op.f('ix_dipevent_detected_at'), 'dipevent', ['detected_at'], unique=False)
    op.create_index(op.f('ix_dipevent_id'), 'dipevent', ['id'], unique=False)
    op.create_index(op.f('ix_dipevent_symbol'), 'dipevent', ['symbol'], unique=False)
    op.create_index(op.f('ix_dipevent_trade_id'), 'dipevent', ['trade_id'], unique=False)
    op.create_index(op.f('ix_dipevent_triggered'), 'dipevent', ['triggered'], unique=False)
    op.create_index(op.f('ix_dipevent_updated_at'), 'dipevent', ['updated_at'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_dipevent_updated_at'), table_name='dipevent')
    op.drop_index(op.f('ix_dipevent_triggered'), table_name='dipevent')
    op.drop_index(op.f('ix_dipevent_trade_id'), table_name='dipevent')
    op.drop_index(op.f('ix_dipevent_symbol'), table_name='dipevent')
    op.drop_index(op.f('ix_dipevent_id'), table_name='dipevent')
    op.drop_index(op.f('ix_dipevent_detected_at'), table_name='dipevent')
    op.drop_index(op.f('ix_dipevent_created_at'), table_name='dipevent')
    op.drop_index(op.f('ix_dipevent_bot_id'), table_name='dipevent')
    op.drop_table('dipevent')
    op.drop_index(op.f('ix_trade_updated_at'), table_name='trade')
    op.drop_index(op.f('ix_trade_symbol'), table_name='trade')
    op.drop_index(op.f('ix_trade_status'), table_name='trade')
    op.drop_index(op.f('ix_trade_side'), table_name='trade')
    op.drop_index(op.f('ix_trade_id'), table_name='trade')
    op.drop_index(op.f('ix_trade_executed_at'), table_name='trade')
    op.drop_index(op.f('ix_trade_exchange_order_id'), table_name='trade')
    op.drop_index(op.f('ix_trade_created_at'), table_name='trade')
    op.drop_index(op.f('ix_trade_bot_id'), table_name='trade')
    op.drop_table('trade')
    op.drop_index(op.f('ix_botstrategy_updated_at'), table_name='botstrategy')
    op.drop_index(op.f('ix_botstrategy_id'), table_name='botstrategy')
    op.drop_index(op.f('ix_botstrategy_created_at'), table_name='botstrategy')
    op.drop_index(op.f('ix_botstrategy_bot_id'), table_name='botstrategy')
    op.drop_index(op.f('ix_botstrategy_active'), table_name='botstrategy')
    op.drop_table('botstrategy')
    op.drop_index(op.f('ix_bot_user_id'), table_name='bot')
    op.drop_index(op.f('ix_bot_updated_at'), table_name='bot')
    op.drop_index(op.f('ix_bot_status'), table_name='bot')
    op.drop_index(op.f('ix_bot_id'), table_name='bot')
    op.drop_index(op.f('ix_bot_created_at'), table_name='bot')
    op.drop_table('bot')
    op.drop_index(op.f('ix_apikey_user_id'), table_name='apikey')
    op.drop_index(op.f('ix_apikey_updated_at'), table_name='apikey')
    op.drop_index(op.f('ix_apikey_is_active'), table_name='apikey')
    op.drop_index(op.f('ix_apikey_id'), table_name='apikey')
    op.drop_index(op.f('ix_apikey_exchange'), table_name='apikey')
    op.drop_index(op.f('ix_apikey_created_at'), table_name='apikey')
    op.drop_table('apikey')
    op.drop_index(op.f('ix_user_username'), table_name='user')
    op.drop_index(op.f('ix_user_updated_at'), table_name='user')
    op.drop_index(op.f('ix_user_is_active'), table_name='user')
    op.drop_index(op.f('ix_user_id'), table_name='user')
    op.drop_index(op.f('ix_user_email'), table_name='user')
    op.drop_index(op.f('ix_user_created_at'), table_name='user')
    op.drop_table('user')
    op.execute('DROP TYPE IF EXISTS orderstatus')
    op.execute('DROP TYPE IF EXISTS ordertype')
    op.execute('DROP TYPE IF EXISTS orderside')
    op.execute('DROP TYPE IF EXISTS botstatus')
    op.execute('DROP TYPE IF EXISTS exchangetype')
