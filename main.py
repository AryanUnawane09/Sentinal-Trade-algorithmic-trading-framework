"""
Sentinel-Trade main entrypoint.

Provides a simple CLI to:
- Run a backtest on historical CSV data.
- Run a simulated live trading loop using a mock broker client.
"""

from __future__ import annotations

import logging
import sys
import time
from pathlib import Path

from engine.backtester import run_backtest
from engine.broker_client import create_broker_client
from engine.risk_manager import RiskConfig, calculate_position_size
from strategies.mean_reversion import MeanReversionStrategy


LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
logging.basicConfig(level=logging.INFO, format=LOG_FORMAT)
logger = logging.getLogger("sentinel_trade")


DATA_DIR = Path("data")


def _prompt_csv_path() -> Path:
    """
    Prompt user for a CSV file path or fall back to a default in `data/`.
    """
    default = DATA_DIR / "sample_ohlcv.csv"
    print(f"Enter path to CSV data file [default: {default}]: ", end="")
    user_input = input().strip()
    return Path(user_input) if user_input else default


def run_backtest_cli() -> None:
    """
    Run a backtest via the CLI using the MeanReversion strategy.
    """
    csv_path = _prompt_csv_path()
    try:
        run_backtest(
            strategy_cls=MeanReversionStrategy,
            csv_path=csv_path,
            cash=100_000.0,
            commission=0.0005,
            plot=False,
        )
    except Exception as exc:  # noqa: BLE001
        logger.exception("Backtest failed: %s", exc)


def run_simulated_live_cli() -> None:
    """
    Run a simulated live trading loop using a mock broker.

    This is a simplified example that:
    - Polls a mock live price.
    - Computes position size using the risk manager.
    - Places mock orders.
    """
    broker = create_broker_client(broker="mock", starting_balance=100_000.0)
    symbol = "MOCK"
    risk_cfg = RiskConfig(risk_per_trade_pct=1.0)

    logger.info("Starting simulated live mode with symbol=%s", symbol)

    try:
        for i in range(1, 6):
            mock_price = 100.0 + i  # toy price path
            broker.set_mock_price(symbol, mock_price)

            balance = broker.get_account_balance()
            entry_price = mock_price
            stop_price = mock_price * 0.99  # 1% stop

            qty = calculate_position_size(
                account_balance=balance,
                entry_price=entry_price,
                stop_price=stop_price,
                risk_config=risk_cfg,
            )

            if qty > 0:
                logger.info(
                    "Simulated tick=%d price=%.2f balance=%.2f qty=%d",
                    i,
                    mock_price,
                    balance,
                    qty,
                )
                broker.place_order(symbol=symbol, qty=qty, side="buy")

            time.sleep(1.0)

        logger.info("Simulated live session completed.")
    except KeyboardInterrupt:
        logger.info("Simulated live mode interrupted by user.")


def main() -> None:
    """
    Main CLI dispatcher.
    """
    menu = (
        "\nSentinel-Trade Menu\n"
        "A) Run Backtest on CSV data\n"
        "B) Run Simulated Live Mode (Mock Broker)\n"
        "Q) Quit\n"
        "Enter choice: "
    )

    while True:
        choice = input(menu).strip().upper()
        if choice == "A":
            run_backtest_cli()
        elif choice == "B":
            run_simulated_live_cli()
        elif choice == "Q":
            print("Exiting Sentinel-Trade.")
            break
        else:
            print("Invalid choice. Please enter A, B, or Q.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Shutting down Sentinel-Trade.")
        sys.exit(0)

