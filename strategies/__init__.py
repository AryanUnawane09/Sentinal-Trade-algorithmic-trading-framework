"""
Sentinel-Trade Strategies Package.

Contains all trading strategy implementations.
"""

from .base_strategy import BaseStrategy
from .mean_reversion import MeanReversionStrategy
from .trend_follower import EMACrossoverStrategy

__all__ = [
    "BaseStrategy",
    "MeanReversionStrategy",
    "EMACrossoverStrategy",
]
