"""Seed data script for development environment."""
import asyncio
import uuid
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from app.core.security import get_password_hash
from app.models import (
    APIKey,
    Base,
    Bot,
    BotStatus,
    BotStrategy,
    DipEvent,
    ExchangeType,
    OrderSide,
    OrderStatus,
    OrderType,
    Trade,
    User
)


async def create_demo_users(session: AsyncSession) -> list[User]:
    """Create demo users."""
    users = []

    # Admin user
    admin = User(
        email="admin@dipbot.com",
        username="admin",
        password_hash=get_password_hash("admin123"),
        is_active=True,
        is_superuser=True
    )
    session.add(admin)
    users.append(admin)

    # Regular user
    user = User(
        email="user@dipbot.com",
        username="trader1",
        password_hash=get_password_hash("password123"),
        is_active=True,
        is_superuser=False
    )
    session.add(user)
    users.append(user)

    # Test user
    test_user = User(
        email="test@dipbot.com",
        username="testuser",
        password_hash=get_password_hash("test123"),
        is_active=True,
        is_superuser=False
    )
    session.add(test_user)
    users.append(test_user)

    await session.commit()
    return users


async def create_demo_api_keys(
    session: AsyncSession, users: list[User]
) -> None:
    """Create demo API keys for users."""
    for user in users[1:]:  # Skip admin
        # Bybit testnet key
        api_key = APIKey(
            user_id=user.id,
            name="Bybit Testnet",
            exchange=ExchangeType.BYBIT_TESTNET,
            is_testnet=True,
            is_active=True,
            permissions={
                "allowed": ["spot", "trade", "read"],
                "restricted": ["withdraw", "transfer"]
            }
        )
        # Set encrypted values (in real app, these would be actual API keys)
        api_key.api_key = (
            "demo_api_key_" + str(uuid.uuid4())[:8]
        )
        api_key.api_secret = (
            "demo_api_secret_" + str(uuid.uuid4())[:8]
        )
        session.add(api_key)

    await session.commit()


async def create_demo_bots(
    session: AsyncSession, users: list[User]
) -> list[Bot]:
    """Create demo bots."""
    bots = []

    # Active bot for user 1
    bot1 = Bot(
        user_id=users[1].id,
        name="BTC Dip Hunter",
        description="Hunts for BTC dips using multiple timeframes",
        status=BotStatus.ACTIVE,
        exchange="BYBIT",
        strategy_config={
            "symbols": ["BTCUSDT"],
            "scan_interval": 60,
            "max_concurrent_trades": 3
        },
        risk_config={
            "max_position_size": 1000,
            "daily_loss_limit": 500,
            "use_stop_loss": True
        },
        performance_metrics={
            "total_trades": 42,
            "winning_trades": 28,
            "total_pnl": 1250.50,
            "win_rate": 66.67
        }
    )
    bot1.last_run = datetime.utcnow() - timedelta(minutes=5)
    session.add(bot1)
    bots.append(bot1)

    # Paused bot for user 1
    bot2 = Bot(
        user_id=users[1].id,
        name="ETH Multi-Strategy",
        description="Multi-strategy bot for ETH with indicators",
        status=BotStatus.PAUSED,
        exchange="BYBIT",
        strategy_config={
            "symbols": ["ETHUSDT", "ETHBTC"],
            "scan_interval": 30
        },
        risk_config={
            "max_position_size": 500,
            "daily_loss_limit": 200
        },
        performance_metrics={
            "total_trades": 15,
            "winning_trades": 9,
            "total_pnl": 320.75,
            "win_rate": 60.0
        }
    )
    session.add(bot2)
    bots.append(bot2)

    # Test bot for test user
    bot3 = Bot(
        user_id=users[2].id,
        name="Test Bot",
        description="Bot for testing strategies",
        status=BotStatus.STOPPED,
        exchange="BYBIT_TESTNET",
        strategy_config={
            "symbols": ["BTCUSDT"],
            "scan_interval": 120
        },
        risk_config={
            "max_position_size": 100,
            "daily_loss_limit": 50
        },
        performance_metrics={}
    )
    session.add(bot3)
    bots.append(bot3)

    await session.commit()
    return bots


async def create_demo_strategies(
    session: AsyncSession, bots: list[Bot]
) -> None:
    """Create demo strategies for bots."""
    # Strategy for bot 1
    strategy1 = BotStrategy(
        bot_id=bots[0].id,
        name="Quick Dip Scalper",
        description="Scalps quick dips with tight stop loss",
        version="2.0.0",
        active=True,
        time_windows=[5, 15, 30],
        dip_percentages=[2, 3, 5],
        order_settings={
            "order_type": "LIMIT",
            "time_in_force": "GTC",
            "post_only": True,
            "limit_offset_percentage": 0.05
        },
        risk_settings={
            "max_position_percentage": 10,
            "max_loss_per_trade": 50,
            "risk_reward_ratio": 2,
            "cooldown_minutes": 30
        },
        max_position_size={"BTCUSDT": 1000, "default": 500},
        position_sizing_method="FIXED",
        max_daily_trades={"BTCUSDT": 10, "default": 5},
        stop_loss_percentage={"BTCUSDT": 2, "default": 3},
        take_profit_percentage={"BTCUSDT": 4, "default": 6},
        market_filters={
            "min_volume_24h": 1000000,
            "max_spread_percentage": 0.1,
            "rsi_oversold_threshold": 35
        },
        indicators_config={
            "rsi": {"period": 14, "oversold": 30, "overbought": 70},
            "bollinger_bands": {"period": 20, "std_dev": 2}
        },
        performance_metrics={
            "backtested": True,
            "sharpe_ratio": 1.8,
            "max_drawdown": 8.5
        }
    )
    session.add(strategy1)

    # Inactive strategy for bot 1
    strategy2 = BotStrategy(
        bot_id=bots[0].id,
        name="Conservative Dip Buyer",
        description="Conservative approach with larger dips",
        version="1.0.0",
        active=False,
        time_windows=[60, 240],
        dip_percentages=[5, 7, 10],
        order_settings={
            "order_type": "MARKET"
        },
        risk_settings={
            "max_position_percentage": 5
        },
        max_position_size={"default": 200},
        position_sizing_method="PERCENTAGE",
        max_daily_trades={"default": 3},
        stop_loss_percentage={"default": 5},
        take_profit_percentage={"default": 10}
    )
    session.add(strategy2)

    await session.commit()


async def create_demo_trades(session: AsyncSession, bots: list[Bot]) -> None:
    """Create demo trades."""
    bot = bots[0]  # Use first bot

    # Successful trade
    trade1 = Trade(
        bot_id=bot.id,
        exchange_order_id="ORD123456",
        symbol="BTCUSDT",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        status=OrderStatus.FILLED,
        quantity=0.01,
        executed_quantity=0.01,
        price=42000,
        executed_price=41950,
        average_price=41950,
        pnl=125.50,
        pnl_percentage=2.98,
        fees=0.42,
        fee_currency="USDT",
        trigger_reason="5min dip of 3.2%"
    )
    trade1.submitted_at = datetime.utcnow() - timedelta(hours=2)
    trade1.executed_at = (
        datetime.utcnow() - timedelta(hours=2) + timedelta(minutes=1)
    )
    session.add(trade1)

    # Pending trade
    trade2 = Trade(
        bot_id=bot.id,
        symbol="BTCUSDT",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        status=OrderStatus.SUBMITTED,
        quantity=0.01,
        price=40000,
        trigger_reason="15min dip of 5.1%"
    )
    trade2.submitted_at = datetime.utcnow() - timedelta(minutes=10)
    session.add(trade2)

    # Failed trade
    trade3 = Trade(
        bot_id=bot.id,
        symbol="BTCUSDT",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        status=OrderStatus.CANCELLED,
        quantity=0.01,
        price=41000,
        error_message=(
            "Order timeout - not filled within 30 seconds"
        )
    )
    trade3.submitted_at = datetime.utcnow() - timedelta(hours=5)
    trade3.cancelled_at = (
        datetime.utcnow() - timedelta(hours=5) + timedelta(seconds=30)
    )
    session.add(trade3)

    await session.commit()


async def create_demo_dip_events(
    session: AsyncSession, bots: list[Bot]
) -> None:
    """Create demo dip events."""
    bot = bots[0]

    # Triggered dip event
    dip1 = DipEvent(
        bot_id=bot.id,
        symbol="BTCUSDT",
        time_window=5,
        percentage_drop=3.2,
        price_at_detection=41800,
        price_before_dip=43200,
        lowest_price=41750,
        volume=125000,
        volume_change=180,
        triggered=True,
        trigger_reason="All conditions met",
        recovered=True,
        recovery_price=42500,
        market_conditions={
            "rsi": 28,
            "volume_spike": True,
            "spread": 0.05
        }
    )
    dip1.detected_at = datetime.utcnow() - timedelta(hours=2)
    dip1.trigger_time = dip1.detected_at + timedelta(seconds=15)
    dip1.recovery_time = dip1.detected_at + timedelta(hours=1)
    session.add(dip1)

    # Skipped dip event
    dip2 = DipEvent(
        bot_id=bot.id,
        symbol="BTCUSDT",
        time_window=15,
        percentage_drop=2.1,
        price_at_detection=42900,
        price_before_dip=43800,
        volume=85000,
        triggered=False,
        skip_reason="Volume too low",
        market_conditions={
            "rsi": 45,
            "volume_spike": False,
            "spread": 0.08
        }
    )
    dip2.detected_at = datetime.utcnow() - timedelta(hours=4)
    session.add(dip2)

    # Recent dip event
    dip3 = DipEvent(
        bot_id=bot.id,
        symbol="BTCUSDT",
        time_window=30,
        percentage_drop=5.5,
        price_at_detection=40500,
        price_before_dip=42900,
        lowest_price=40450,
        volume=250000,
        volume_change=320,
        triggered=True,
        trigger_reason="Strong dip with volume spike",
        recovered=False
    )
    dip3.detected_at = datetime.utcnow() - timedelta(minutes=30)
    dip3.trigger_time = dip3.detected_at + timedelta(seconds=10)
    session.add(dip3)

    await session.commit()


async def seed_database() -> None:
    """Main function to seed the database."""
    # Create async engine
    engine = create_async_engine(
        (
            f"postgresql+asyncpg://{settings.POSTGRES_USER}:"
            f"{settings.POSTGRES_PASSWORD}@{settings.POSTGRES_SERVER}:"
            f"{settings.POSTGRES_PORT}/{settings.POSTGRES_DB}"
        ),
        echo=True
    )

    # Create all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Create session
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with async_session() as session:
        try:
            print("Creating demo users...")
            users = await create_demo_users(session)
            print(f"Created {len(users)} users")

            print("Creating demo API keys...")
            await create_demo_api_keys(session, users)
            print("Created API keys")

            print("Creating demo bots...")
            bots = await create_demo_bots(session, users)
            print(f"Created {len(bots)} bots")

            print("Creating demo strategies...")
            await create_demo_strategies(session, bots)
            print("Created strategies")

            print("Creating demo trades...")
            await create_demo_trades(session, bots)
            print("Created trades")

            print("Creating demo dip events...")
            await create_demo_dip_events(session, bots)
            print("Created dip events")

            print("\n✅ Database seeded successfully!")
            print("\nDemo credentials:")
            print("  Admin: admin@dipbot.com / admin123")
            print("  User: user@dipbot.com / password123")
            print("  Test: test@dipbot.com / test123")

        except Exception as e:
            print(f"❌ Error seeding database: {e}")
            await session.rollback()
            raise

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed_database())
