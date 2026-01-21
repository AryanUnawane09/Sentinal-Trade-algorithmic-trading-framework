"""
Sentinel-Trade Web UI using Streamlit.

Provides an intuitive web interface for:
- Running backtests on historical data
- Simulated live trading
- Risk management calculations
- Strategy performance visualization
"""

from __future__ import annotations

import logging
import time
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

from engine.backtester import run_backtest
from engine.broker_client import create_broker_client
from engine.risk_manager import RiskConfig, calculate_position_size
from strategies.mean_reversion import MeanReversionStrategy
from strategies.trend_follower import EMACrossoverStrategy


# Configure logging to work with Streamlit
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger("sentinel_trade_ui")

# Page configuration
st.set_page_config(
    page_title="Sentinel-Trade",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for better styling
st.markdown(
    """
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    .success-box {
        background-color: #d4edda;
        border: 1px solid #c3e6cb;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 1rem 0;
    }
    .error-box {
        background-color: #f8d7da;
        border: 1px solid #f5c6cb;
        border-radius: 0.5rem;
        padding: 1rem;
        margin: 1rem 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def init_session_state() -> None:
    """Initialize session state variables."""
    if "backtest_results" not in st.session_state:
        st.session_state.backtest_results = None
    if "live_trading_active" not in st.session_state:
        st.session_state.live_trading_active = False
    if "broker_client" not in st.session_state:
        st.session_state.broker_client = None


def render_header() -> None:
    """Render the main header."""
    st.markdown('<div class="main-header">📈 Sentinel-Trade Framework</div>', unsafe_allow_html=True)
    st.markdown(
        "**Professional Algorithmic Trading Framework** | "
        "Backtesting • Risk Management • Broker Integration",
        unsafe_allow_html=True,
    )
    st.divider()


def render_sidebar() -> str:
    """Render sidebar navigation and return selected page."""
    st.sidebar.title("Navigation")
    page = st.sidebar.radio(
        "Select Mode",
        ["🏠 Dashboard", "📊 Backtest", "⚡ Live Trading", "🎯 Risk Calculator"],
    )

    st.sidebar.divider()
    st.sidebar.markdown("### Framework Info")
    st.sidebar.info(
        "**Sentinel-Trade** is a modular algorithmic trading framework "
        "designed for strategy development, backtesting, and broker integration."
    )

    st.sidebar.markdown("### Quick Stats")
    if st.session_state.backtest_results:
        st.sidebar.success("✅ Backtest completed")
    else:
        st.sidebar.info("⏳ No backtest run yet")

    return page


def render_dashboard() -> None:
    """Render the main dashboard page."""
    st.header("Dashboard")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Strategies Available", "2", "Mean Reversion, EMA Crossover")
    with col2:
        st.metric("Broker Modes", "2", "Alpaca, Mock")
    with col3:
        st.metric("Risk Model", "Fixed %", "1% per trade")
    with col4:
        st.metric("Backtesting Engine", "Backtrader", "Event-driven")

    st.divider()

    st.subheader("📋 Available Strategies")
    strategy_col1, strategy_col2 = st.columns(2)

    with strategy_col1:
        st.markdown("#### Mean Reversion Strategy")
        st.markdown(
            """
            - **Indicators**: Bollinger Bands (20-period) + RSI (14-period)
            - **Entry**: Price < Lower BB & RSI < 30
            - **Exit**: Price >= Mid BB or RSI > 55
            """
        )

    with strategy_col2:
        st.markdown("#### EMA Crossover Strategy")
        st.markdown(
            """
            - **Indicators**: Fast EMA (12) & Slow EMA (26)
            - **Entry**: Fast EMA crosses above Slow EMA
            - **Exit**: Fast EMA crosses below Slow EMA
            """
        )

    st.divider()

    st.subheader("🚀 Quick Start")
    st.markdown(
        """
        1. **Backtest**: Upload a CSV file with OHLCV data and run a backtest
        2. **Live Trading**: Simulate live trading with a mock broker
        3. **Risk Calculator**: Calculate position sizes based on risk parameters
        """
    )


def render_backtest_page() -> None:
    """Render the backtesting page."""
    st.header("📊 Backtest Strategy")

    with st.form("backtest_form"):
        col1, col2 = st.columns(2)

        with col1:
            strategy_choice = st.selectbox(
                "Select Strategy",
                ["Mean Reversion", "EMA Crossover"],
                help="Choose the trading strategy to backtest",
            )

            uploaded_file = st.file_uploader(
                "Upload CSV Data",
                type=["csv"],
                help="CSV file must contain: datetime, open, high, low, close, volume columns",
            )

            csv_path_input = st.text_input(
                "Or enter CSV file path",
                value="data/sample_ohlcv.csv",
                help="Path to CSV file on disk",
            )

        with col2:
            initial_cash = st.number_input(
                "Initial Cash ($)",
                min_value=1000.0,
                max_value=10_000_000.0,
                value=100_000.0,
                step=10_000.0,
            )

            commission = st.number_input(
                "Commission Rate (%)",
                min_value=0.0,
                max_value=1.0,
                value=0.05,
                step=0.01,
                format="%.4f",
                help="Commission as percentage (e.g., 0.05 = 0.05%)",
            )

            plot_results = st.checkbox("Plot Results", value=False)

        submitted = st.form_submit_button("🚀 Run Backtest", use_container_width=True)

    if submitted:
        # Determine strategy class
        strategy_map = {
            "Mean Reversion": MeanReversionStrategy,
            "EMA Crossover": EMACrossoverStrategy,
        }
        strategy_cls = strategy_map[strategy_choice]

        # Handle file input
        csv_path = None
        if uploaded_file is not None:
            # Save uploaded file temporarily
            data_dir = Path("data")
            data_dir.mkdir(exist_ok=True)
            temp_path = data_dir / uploaded_file.name
            with open(temp_path, "wb") as f:
                f.write(uploaded_file.getbuffer())
            csv_path = temp_path
        elif csv_path_input:
            csv_path = Path(csv_path_input)

        if csv_path is None or not Path(csv_path).exists():
            st.error("❌ Please upload a CSV file or provide a valid file path.")
            return

        # Run backtest
        with st.spinner("Running backtest... This may take a moment."):
            try:
                cerebro = run_backtest(
                    strategy_cls=strategy_cls,
                    csv_path=csv_path,
                    cash=initial_cash,
                    commission=commission / 100.0,  # Convert percentage to fraction
                    plot=False,  # Don't plot in Streamlit
                )

                final_value = cerebro.broker.getvalue()
                return_pct = ((final_value - initial_cash) / initial_cash) * 100

                st.session_state.backtest_results = {
                    "strategy": strategy_choice,
                    "initial_cash": initial_cash,
                    "final_value": final_value,
                    "return_pct": return_pct,
                    "cerebro": cerebro,
                }

                st.success("✅ Backtest completed successfully!")

                # Display results
                st.subheader("📈 Backtest Results")

                result_col1, result_col2, result_col3 = st.columns(3)
                with result_col1:
                    st.metric("Initial Cash", f"${initial_cash:,.2f}")
                with result_col2:
                    st.metric("Final Value", f"${final_value:,.2f}")
                with result_col3:
                    st.metric(
                        "Total Return",
                        f"{return_pct:.2f}%",
                        delta=f"${final_value - initial_cash:,.2f}",
                    )

                # Show some trade statistics if available
                st.info(f"Strategy: **{strategy_choice}** | Commission: **{commission}%**")

            except Exception as e:  # noqa: BLE001
                logger.exception("Backtest failed")
                st.error(f"❌ Backtest failed: {str(e)}")

    # Show previous results if available
    if st.session_state.backtest_results:
        st.divider()
        st.subheader("📊 Previous Backtest Results")
        results = st.session_state.backtest_results
        st.json({
            "strategy": results["strategy"],
            "initial_cash": results["initial_cash"],
            "final_value": results["final_value"],
            "return_pct": results["return_pct"],
        })


def render_live_trading_page() -> None:
    """Render the live trading simulation page."""
    st.header("⚡ Live Trading Simulation")

    st.info(
        "This mode simulates live trading using a **Mock Broker** for testing. "
        "In production, this would connect to Alpaca Markets or another broker API."
    )

    col1, col2 = st.columns(2)

    with col1:
        symbol = st.text_input("Symbol", value="MOCK", help="Trading symbol")
        starting_balance = st.number_input(
            "Starting Balance ($)",
            min_value=1000.0,
            max_value=1_000_000.0,
            value=100_000.0,
            step=10_000.0,
        )

    with col2:
        risk_pct = st.number_input(
            "Risk Per Trade (%)",
            min_value=0.1,
            max_value=10.0,
            value=1.0,
            step=0.1,
            help="Percentage of account to risk per trade",
        )
        num_ticks = st.number_input(
            "Number of Ticks",
            min_value=1,
            max_value=100,
            value=5,
            step=1,
            help="Number of simulated price ticks",
        )

    col_start, col_stop = st.columns(2)
    with col_start:
        if st.button("▶️ Start Live Trading", type="primary", use_container_width=True):
            if not st.session_state.live_trading_active:
                st.session_state.broker_client = create_broker_client(
                    broker="mock",
                    starting_balance=starting_balance,
                )
                st.session_state.live_trading_active = True
                st.session_state.tick_count = 0
                st.session_state.live_results = []
                st.rerun()

    with col_stop:
        if st.button("⏹️ Stop Trading", use_container_width=True):
            st.session_state.live_trading_active = False
            st.rerun()

    # Live trading loop simulation
    if st.session_state.live_trading_active:
        broker = st.session_state.broker_client
        risk_cfg = RiskConfig(risk_per_trade_pct=risk_pct)

        # Create placeholder for live updates
        status_placeholder = st.empty()
        results_placeholder = st.empty()

        for i in range(1, num_ticks + 1):
            if not st.session_state.live_trading_active:
                break

            mock_price = 100.0 + i * 0.5  # Simulated price movement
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

            tick_data = {
                "tick": i,
                "price": mock_price,
                "balance": balance,
                "qty": qty,
            }

            if qty > 0:
                broker.place_order(symbol=symbol, qty=qty, side="buy")
                tick_data["action"] = f"BUY {qty} shares @ ${mock_price:.2f}"

            st.session_state.live_results.append(tick_data)

            # Update UI
            with status_placeholder.container():
                st.success(f"🟢 Live Trading Active | Tick {i}/{num_ticks}")

            with results_placeholder.container():
                if st.session_state.live_results:
                    df = pd.DataFrame(st.session_state.live_results)
                    st.dataframe(df, use_container_width=True)

                    # Show current balance
                    current_balance = broker.get_account_balance()
                    st.metric("Current Account Balance", f"${current_balance:,.2f}")

            time.sleep(0.5)  # Small delay for visualization

        st.session_state.live_trading_active = False
        st.success("✅ Live trading simulation completed!")


def render_risk_calculator() -> None:
    """Render the risk management calculator page."""
    st.header("🎯 Risk Management Calculator")

    st.markdown(
        """
        Calculate the optimal position size based on:
        - Account balance
        - Entry price
        - Stop-loss price
        - Risk percentage per trade
        """
    )

    col1, col2 = st.columns(2)

    with col1:
        account_balance = st.number_input(
            "Account Balance ($)",
            min_value=100.0,
            max_value=10_000_000.0,
            value=100_000.0,
            step=1_000.0,
        )

        entry_price = st.number_input(
            "Entry Price ($)",
            min_value=0.01,
            max_value=10_000.0,
            value=100.0,
            step=0.01,
        )

    with col2:
        stop_price = st.number_input(
            "Stop-Loss Price ($)",
            min_value=0.01,
            max_value=10_000.0,
            value=99.0,
            step=0.01,
        )

        risk_pct = st.number_input(
            "Risk Per Trade (%)",
            min_value=0.1,
            max_value=10.0,
            value=1.0,
            step=0.1,
        )

    if st.button("Calculate Position Size", type="primary", use_container_width=True):
        risk_cfg = RiskConfig(risk_per_trade_pct=risk_pct)

        position_size = calculate_position_size(
            account_balance=account_balance,
            entry_price=entry_price,
            stop_price=stop_price,
            risk_config=risk_cfg,
        )

        risk_amount = account_balance * (risk_pct / 100.0)
        price_delta = abs(entry_price - stop_price)
        stop_pct = (price_delta / entry_price) * 100.0

        st.divider()
        st.subheader("📊 Calculation Results")

        result_col1, result_col2, result_col3, result_col4 = st.columns(4)

        with result_col1:
            st.metric("Position Size", f"{position_size:,} shares")
        with result_col2:
            st.metric("Risk Amount", f"${risk_amount:,.2f}")
        with result_col3:
            st.metric("Price Delta", f"${price_delta:.2f}")
        with result_col4:
            st.metric("Stop Loss %", f"{stop_pct:.2f}%")

        # Show formula explanation
        st.info(
            f"""
            **Formula**: `Position Size = (Account Balance × Risk %) / |Entry - Stop|`
            
            - Risk Amount: ${risk_amount:,.2f} ({risk_pct}% of ${account_balance:,.2f})
            - Price Distance: ${price_delta:.2f}
            - **Recommended Position**: {position_size:,} shares
            - **Total Position Value**: ${position_size * entry_price:,.2f}
            """
        )


def main() -> None:
    """Main UI entry point."""
    init_session_state()
    render_header()

    page = render_sidebar()

    if page == "🏠 Dashboard":
        render_dashboard()
    elif page == "📊 Backtest":
        render_backtest_page()
    elif page == "⚡ Live Trading":
        render_live_trading_page()
    elif page == "🎯 Risk Calculator":
        render_risk_calculator()


if __name__ == "__main__":
    main()
