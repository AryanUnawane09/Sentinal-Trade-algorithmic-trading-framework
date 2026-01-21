"""
Trend-following strategies for Sentinel-Trade.

Includes a simple EMA crossover implementation.
"""

import logging

import backtrader as bt

from .base_strategy import BaseStrategy


logger = logging.getLogger(__name__)


class EMACrossoverStrategy(BaseStrategy):
    """
    Simple EMA crossover trend-following strategy.

    - Go long when fast EMA crosses above slow EMA.
    - Exit (or go flat) when fast EMA crosses below slow EMA.
    """

    params = dict(
        fast_period=10,
        slow_period=50,
    )

    def __init__(self) -> None:
        """
        Initialize indicators and state.
        """
        self.ema_fast = bt.indicators.EMA(self.data.close, period=self.p.fast_period)
        self.ema_slow = bt.indicators.EMA(self.data.close, period=self.p.slow_period)
        self.crossover = bt.indicators.CrossOver(self.ema_fast, self.ema_slow)
        self.order = None

    def next(self) -> None:
        """
        Main EMA crossover logic.
        """
        if self.order:
            return

        if not self.position:
            if self.crossover > 0:
                self.log(
                    f"EMA Bullish Crossover - Fast: {self.ema_fast[0]:.2f}, "
                    f"Slow: {self.ema_slow[0]:.2f}",
                )
                self.order = self.buy()
        else:
            if self.crossover < 0:
                self.log(
                    f"EMA Bearish Crossover - Fast: {self.ema_fast[0]:.2f}, "
                    f"Slow: {self.ema_slow[0]:.2f}",
                )
                self.order = self.sell()


__all__ = ["EMACrossoverStrategy"]

