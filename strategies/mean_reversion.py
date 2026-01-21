"""
Mean reversion strategy implementation.

Uses a 20-period Bollinger Band and 14-period RSI to generate
entry/exit signals.
"""

import logging
import backtrader as bt

from .base_strategy import BaseStrategy


logger = logging.getLogger(__name__)


class MeanReversionStrategy(BaseStrategy):
    """
    Bollinger Band + RSI mean reversion strategy.

    Logic (long-only example):
    - Enter long when price closes below lower Bollinger Band and RSI < 30.
    - Exit long when price reverts to middle band or RSI > 55.
    """

    params = dict(
        bb_period=20,
        bb_devfactor=2.0,
        rsi_period=14,
        rsi_oversold=30.0,
        rsi_exit=55.0,
    )

    def __init__(self) -> None:
        """
        Initialize indicators and state.
        """
        # Bollinger Bands on close
        self.bb = bt.indicators.BollingerBands(
            self.data.close,
            period=self.p.bb_period,
            devfactor=self.p.bb_devfactor,
        )
        # RSI (guard against division-by-zero when there are no losses in window)
        try:
            self.rsi = bt.indicators.RSI(
                self.data.close,
                period=self.p.rsi_period,
                safediv=True,
            )
        except TypeError:
            # Older Backtrader versions may not support `safediv`
            self.rsi = bt.indicators.RSI(
                self.data.close,
                period=self.p.rsi_period,
            )

        self.order: bt.Order | None = None

    def notify_order(self, order: bt.Order) -> None:
        """
        Handle order notifications and log fills.

        Parameters
        ----------
        order : bt.Order
            Order object from Backtrader.
        """
        if order.status in (order.Submitted, order.Accepted):
            return

        if order.status in (order.Completed,):
            if order.isbuy():
                self.log(
                    f"BUY EXECUTED, Price: {order.executed.price:.2f}, "
                    f"Size: {order.executed.size:.2f}",
                )
            elif order.issell():
                self.log(
                    f"SELL EXECUTED, Price: {order.executed.price:.2f}, "
                    f"Size: {order.executed.size:.2f}",
                )
        elif order.status in (order.Canceled, order.Margin, order.Rejected):
            self.log("Order Canceled/Margin/Rejected")

        # Reset current order handle
        self.order = None

    def next(self) -> None:
        """
        Main strategy logic executed on each new bar.
        """
        if self.order:
            # Awaiting pending order
            return

        close = self.data.close[0]
        lower = self.bb.lines.bot[0]
        mid = self.bb.lines.mid[0]
        rsi = float(self.rsi[0])

        if not self.position:
            # Entry condition: price below lower band and oversold RSI
            if close < lower and rsi < self.p.rsi_oversold:
                self.log(
                    f"ENTRY SIGNAL - Close: {close:.2f}, Lower BB: {lower:.2f}, "
                    f"RSI: {rsi:.2f}",
                )
                self.order = self.buy()
        else:
            # Exit condition: mean reversion to mid band or RSI recovery
            if close >= mid or rsi > self.p.rsi_exit:
                self.log(
                    f"EXIT SIGNAL - Close: {close:.2f}, Mid BB: {mid:.2f}, "
                    f"RSI: {rsi:.2f}",
                )
                self.order = self.sell()


__all__: list[str] = ["MeanReversionStrategy"]

