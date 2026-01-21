"""
Broker client abstraction for Sentinel-Trade.

Provides a unified interface that can switch between a real broker
implementation (e.g. Alpaca) and a local mock broker for testing.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal


logger = logging.getLogger(__name__)


class BaseBrokerClient(ABC):
    """
    Abstract broker client interface.

    Concrete implementations must provide pricing, order placement,
    and account balance retrieval.
    """

    @abstractmethod
    def get_live_price(self, symbol: str) -> float:
        """
        Get the latest traded price for a symbol.

        Parameters
        ----------
        symbol : str
            Ticker symbol, e.g. "AAPL".

        Returns
        -------
        float
            Latest price.
        """

    @abstractmethod
    def place_order(
        self,
        symbol: str,
        qty: int,
        side: Literal["buy", "sell"],
        order_type: Literal["market", "limit"] = "market",
        limit_price: float | None = None,
    ) -> dict:
        """
        Place an order with the broker.

        Parameters
        ----------
        symbol : str
            Ticker symbol.
        qty : int
            Quantity of shares/contracts.
        side : {"buy", "sell"}
            Order side.
        order_type : {"market", "limit"}, optional
            Type of order to place.
        limit_price : float, optional
            Limit price, required if `order_type` is "limit".

        Returns
        -------
        dict
            Broker-specific order representation or acknowledgement.
        """

    @abstractmethod
    def get_account_balance(self) -> float:
        """
        Retrieve current account equity/cash balance.

        Returns
        -------
        float
            Account balance.
        """


@dataclass
class AlpacaConfig:
    """
    Placeholder configuration for Alpaca broker.

    Attributes
    ----------
    api_key : str
        Alpaca API key ID.
    api_secret : str
        Alpaca API secret key.
    base_url : str
        Base URL for Alpaca API (use paper trading endpoint for testing).
    """

    api_key: str = "YOUR_ALPACA_API_KEY"
    api_secret: str = "YOUR_ALPACA_SECRET_KEY"
    base_url: str = "https://paper-api.alpaca.markets"


class AlpacaBrokerClient(BaseBrokerClient):
    """
    Minimal Alpaca broker client wrapper.

    This implementation is intentionally lightweight and uses placeholders
    for credentials. Hook it up to the official Alpaca SDK or REST
    endpoints as needed.
    """

    def __init__(self, config: AlpacaConfig | None = None) -> None:
        self.config = config or AlpacaConfig()
        logger.info("Initialized AlpacaBrokerClient with base_url=%s", self.config.base_url)

    def get_live_price(self, symbol: str) -> float:
        """
        Get the latest traded price for a symbol via Alpaca.

        Notes
        -----
        This is a placeholder. Integrate Alpaca's market data API or SDK
        here for production usage.
        """
        logger.warning("Alpaca live price lookup is not yet implemented. Symbol=%s", symbol)
        raise NotImplementedError("Connect this method to Alpaca's market data API.")

    def place_order(
        self,
        symbol: str,
        qty: int,
        side: Literal["buy", "sell"],
        order_type: Literal["market", "limit"] = "market",
        limit_price: float | None = None,
    ) -> dict:
        """
        Place an order via Alpaca.

        Notes
        -----
        This is a placeholder. Integrate Alpaca's trading API here.
        """
        logger.warning(
            "Alpaca order placement not implemented. side=%s symbol=%s qty=%d",
            side,
            symbol,
            qty,
        )
        raise NotImplementedError("Connect this method to Alpaca's trading API.")

    def get_account_balance(self) -> float:
        """
        Get account balance via Alpaca.

        Notes
        -----
        This is a placeholder. Integrate Alpaca's account API here.
        """
        logger.warning("Alpaca account balance lookup not implemented.")
        raise NotImplementedError("Connect this method to Alpaca's account API.")


class MockBrokerClient(BaseBrokerClient):
    """
    Simple in-memory mock broker client for local testing.
    """

    def __init__(self, starting_balance: float = 100_000.0) -> None:
        self._cash = float(starting_balance)
        self._positions: dict[str, int] = {}
        self._last_prices: dict[str, float] = {}
        logger.info(
            "Initialized MockBrokerClient with starting_balance=%.2f",
            starting_balance,
        )

    def set_mock_price(self, symbol: str, price: float) -> None:
        """
        Manually set the mock market price for a symbol.
        Useful in tests or simulated environments.
        """
        self._last_prices[symbol] = price
        logger.debug("Set mock price: %s -> %.4f", symbol, price)

    def get_live_price(self, symbol: str) -> float:
        """
        Return the last set mock price for a symbol.
        """
        price = self._last_prices.get(symbol)
        if price is None:
            logger.error("No mock price set for symbol=%s", symbol)
            raise ValueError(f"No mock price set for symbol {symbol}")
        return price

    def place_order(
        self,
        symbol: str,
        qty: int,
        side: Literal["buy", "sell"],
        order_type: Literal["market", "limit"] = "market",
        limit_price: float | None = None,
    ) -> dict:
        """
        Place a mock order and update internal cash/position state.
        """
        price = self.get_live_price(symbol)
        notional = price * qty

        if side == "buy":
            if notional > self._cash:
                logger.error(
                    "Insufficient cash for buy order: needed=%.2f available=%.2f",
                    notional,
                    self._cash,
                )
                raise ValueError("Insufficient cash for buy order.")
            self._cash -= notional
            self._positions[symbol] = self._positions.get(symbol, 0) + qty
        else:
            current = self._positions.get(symbol, 0)
            if qty > current:
                logger.error(
                    "Insufficient position for sell order: requested=%d held=%d",
                    qty,
                    current,
                )
                raise ValueError("Insufficient position quantity for sell order.")
            self._cash += notional
            self._positions[symbol] = current - qty

        logger.info(
            "Mock %s order executed: %s qty=%d price=%.4f cash=%.2f position=%d",
            side,
            symbol,
            qty,
            price,
            self._cash,
            self._positions.get(symbol, 0),
        )

        return {
            "symbol": symbol,
            "qty": qty,
            "side": side,
            "price": price,
            "order_type": order_type,
            "status": "filled",
        }

    def get_account_balance(self) -> float:
        """
        Return the current mock cash balance.
        """
        return self._cash


def create_broker_client(
    broker: Literal["alpaca", "mock"] = "mock",
    **kwargs,
) -> BaseBrokerClient:
    """
    Factory function to create a broker client.

    Parameters
    ----------
    broker : {"alpaca", "mock"}, optional
        Broker backend to use. Defaults to "mock".
    **kwargs
        Additional keyword arguments forwarded to the specific client
        constructor.

    Returns
    -------
    BaseBrokerClient
        Concrete broker client instance.
    """
    if broker == "alpaca":
        config = kwargs.get("config")
        return AlpacaBrokerClient(config=config)

    if broker == "mock":
        starting_balance = kwargs.get("starting_balance", 100_000.0)
        return MockBrokerClient(starting_balance=starting_balance)

    raise ValueError(f"Unsupported broker type: {broker}")


__all__ = [
    "BaseBrokerClient",
    "AlpacaBrokerClient",
    "AlpacaConfig",
    "MockBrokerClient",
    "create_broker_client",
]

