"""
Sentinel-Trade Engine Package.

Contains backtesting, risk management, and broker client modules.
"""

from .backtester import run_backtest
from .broker_client import (
    BaseBrokerClient,
    AlpacaBrokerClient,
    MockBrokerClient,
    create_broker_client,
)
from .risk_manager import RiskConfig, calculate_position_size

__all__ = [
    "run_backtest",
    "BaseBrokerClient",
    "AlpacaBrokerClient",
    "MockBrokerClient",
    "create_broker_client",
    "RiskConfig",
    "calculate_position_size",
]
