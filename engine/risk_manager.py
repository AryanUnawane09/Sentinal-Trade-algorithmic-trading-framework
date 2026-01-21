"""
Risk management utilities for Sentinel-Trade.

Provides position sizing based on fixed-fractional risk.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass


logger = logging.getLogger(__name__)


@dataclass
class RiskConfig:
    """
    Configuration for risk management.

    Parameters
    ----------
    risk_per_trade_pct : float
        Fraction of account equity to risk per trade (e.g. 1.0 for 1%).
    """

    risk_per_trade_pct: float = 1.0


def calculate_position_size(
    account_balance: float,
    entry_price: float,
    stop_price: float,
    risk_config: RiskConfig | None = None,
) -> int:
    """
    Calculate position size based on fixed percentage risk per trade.

    The idea is:
    \\[
    \\text{shares} =
        \\left\\lfloor
        \\frac{\\text{account_balance} \\times (\\text{risk_pct} / 100)}
        {\\lvert entry\\_price - stop\\_price \\rvert}
        \\right\\rfloor
    \\]

    Parameters
    ----------
    account_balance : float
        Current account equity.
    entry_price : float
        Proposed trade entry price.
    stop_price : float
        Hard stop-loss price.
    risk_config : RiskConfig, optional
        Risk configuration. If omitted, a default of 1% risk per trade
        is used.

    Returns
    -------
    int
        Number of shares/contracts to trade. Returns 0 if the calculated
        size is non-positive or invalid (e.g. zero price distance).
    """
    cfg = risk_config or RiskConfig()

    if account_balance <= 0:
        logger.warning("Account balance must be positive, got %.2f", account_balance)
        return 0

    price_delta = abs(entry_price - stop_price)
    if price_delta <= 0:
        logger.warning(
            "Entry and stop prices must differ, got entry=%.4f stop=%.4f",
            entry_price,
            stop_price,
        )
        return 0

    risk_amount = account_balance * (cfg.risk_per_trade_pct / 100.0)
    if risk_amount <= 0:
        logger.warning(
            "Risk amount computed as non-positive, balance=%.2f risk_pct=%.2f",
            account_balance,
            cfg.risk_per_trade_pct,
        )
        return 0

    position_size = risk_amount / price_delta
    shares = int(position_size)

    logger.info(
        "Calculated position size: balance=%.2f entry=%.4f stop=%.4f "
        "risk_pct=%.2f shares=%d",
        account_balance,
        entry_price,
        stop_price,
        cfg.risk_per_trade_pct,
        shares,
    )

    return max(shares, 0)


__all__ = ["RiskConfig", "calculate_position_size"]

