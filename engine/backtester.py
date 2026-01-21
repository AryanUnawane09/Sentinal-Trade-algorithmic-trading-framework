"""
Backtesting engine for Sentinel-Trade.

Wraps Backtrader's Cerebro engine to run strategies against
historical CSV data.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Type

import backtrader as bt
import pandas as pd


logger = logging.getLogger(__name__)


def _load_csv_data(
    csv_path: str | Path,
    datetime_col: str = "datetime",
    open_col: str = "open",
    high_col: str = "high",
    low_col: str = "low",
    close_col: str = "close",
    volume_col: str = "volume",
) -> bt.feeds.PandasData:
    """
    Load a CSV file into a Backtrader `PandasData` feed.

    Parameters
    ----------
    csv_path : str or Path
        Path to CSV file containing OHLCV data.
    datetime_col, open_col, high_col, low_col, close_col, volume_col : str
        Column names in the CSV.

    Returns
    -------
    bt.feeds.PandasData
        Data feed ready to be added to Cerebro.
    """
    csv_path = Path(csv_path)
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV data file not found: {csv_path}")

    df = pd.read_csv(csv_path)

    if datetime_col not in df.columns:
        raise ValueError(f"CSV must contain '{datetime_col}' column.")

    # Normalize columns to lowercase for Backtrader's default PandasData mapping.
    df.columns = [str(c).strip().lower() for c in df.columns]
    datetime_col = datetime_col.lower()
    open_col = open_col.lower()
    high_col = high_col.lower()
    low_col = low_col.lower()
    close_col = close_col.lower()
    volume_col = volume_col.lower()

    required = {datetime_col, open_col, high_col, low_col, close_col, volume_col}
    missing = required.difference(df.columns)
    if missing:
        raise ValueError(f"CSV missing required columns: {sorted(missing)}")

    df[datetime_col] = pd.to_datetime(df[datetime_col])
    df.set_index(datetime_col, inplace=True)

    # With lowercase columns named open/high/low/close/volume, Backtrader's
    # default PandasData mapping works without custom param overrides.
    data_feed = bt.feeds.PandasData(dataname=df)
    return data_feed


def run_backtest(
    strategy_cls: Type[bt.Strategy],
    csv_path: str | Path,
    cash: float = 100_000.0,
    commission: float = 0.001,
    plot: bool = False,
) -> bt.Cerebro:
    """
    Run a backtest for the given strategy using historical CSV data.

    Parameters
    ----------
    strategy_cls : Type[bt.Strategy]
        Strategy class to instantiate and add to Cerebro.
    csv_path : str or Path
        Path to CSV data file.
    cash : float, optional
        Starting cash for the backtest.
    commission : float, optional
        Commission rate per trade (as fraction).
    plot : bool, optional
        If True, plot the result using Backtrader's built-in plotting.

    Returns
    -------
    bt.Cerebro
        Configured Cerebro instance after running the backtest.
    """
    cerebro = bt.Cerebro()
    cerebro.addstrategy(strategy_cls)

    data_feed = _load_csv_data(csv_path)
    cerebro.adddata(data_feed)

    cerebro.broker.setcash(cash)
    cerebro.broker.setcommission(commission=commission)

    logger.info(
        "Starting backtest: strategy=%s csv=%s cash=%.2f commission=%.4f",
        strategy_cls.__name__,
        csv_path,
        cash,
        commission,
    )
    starting_value = cerebro.broker.getvalue()
    logger.info("Starting Portfolio Value: %.2f", starting_value)

    cerebro.run()

    final_value = cerebro.broker.getvalue()
    logger.info("Final Portfolio Value: %.2f", final_value)

    if plot:
        cerebro.plot()

    return cerebro


__all__ = ["run_backtest"]

