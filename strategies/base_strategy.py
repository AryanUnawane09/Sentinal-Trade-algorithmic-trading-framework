"""
Base strategy module for Sentinel-Trade.

Defines a common Backtrader strategy base class that all concrete
strategies should inherit from.
"""

import logging

import backtrader as bt


logger = logging.getLogger(__name__)


class BaseStrategy(bt.Strategy):
    """
    Abstract base class for all Sentinel-Trade strategies.

    This class extends Backtrader's `bt.Strategy` and adds a few
    convenience hooks and common logging utilities.
    """

    def log(self, msg: str) -> None:
        """
        Log a message with date information.

        Parameters
        ----------
        msg : str
            Message to log.
        """
        dt = self.datas[0].datetime.date(0)
        logger.info("%s - %s", dt.isoformat(), msg)

    def next(self) -> None:
        """
        Backtrader's main event-loop method.

        All child strategies must implement their trading logic here.
        """

