import numpy as np
import pandas as pd
import streamlit as st
from datetime import datetime
from modules.charts import ChartGenerator


def upload_section(data_handler):
    """File upload section for sidebar"""
    st.sidebar.subheader("📁 Upload Strategy Files")

    uploaded_files = st.sidebar.file_uploader(
        "Choose CSV files",
        type="csv",
        accept_multiple_files=True,
        help="Upload one or more CSV files containing strategy data",
    )

    if uploaded_files:
        for uploaded_file in uploaded_files:
            strategy_name = uploaded_file.name.replace(".csv", "")

            if strategy_name not in st.session_state.strategies:
                with st.spinner(f"Processing {strategy_name}..."):
                    strategy_data, message = data_handler.load_strategy(
                        uploaded_file, strategy_name
                    )

                    if strategy_data:
                        st.session_state.strategies[strategy_name] = strategy_data
                        st.toast(f"✅ {strategy_name}: {message}")
                    else:
                        st.toast(f"❌ {strategy_name}: {message}")


def sidebar_navigation():
    """Sidebar navigation with page links"""
    st.sidebar.subheader("📅 Menu")

    st.sidebar.write("**Portfolio Page:**")

    # Portfolio page link
    if st.sidebar.button(
        "📈 Portfolio",
        use_container_width=True,
        type="primary" if st.session_state.current_page == "Portfolio" else "secondary",
    ):
        st.session_state.current_page = "Portfolio"
        st.rerun()

    # Strategy page links
    if st.session_state.strategies:
        st.sidebar.write("**Strategy Pages:**")
        for strategy_name in st.session_state.strategies.keys():
            col1, col2 = st.sidebar.columns([4, 1])
            with col1:
                if st.button(
                    f"📊 {strategy_name}",
                    key=f"nav_{strategy_name}",
                    use_container_width=True,
                    type=(
                        "primary"
                        if st.session_state.current_page == strategy_name
                        else "secondary"
                    ),
                ):
                    st.session_state.current_page = strategy_name
                    st.rerun()
            with col2:
                if st.button(
                    "🗑️", key=f"delete_{strategy_name}", help="Remove strategy"
                ):
                    del st.session_state.strategies[strategy_name]
                    # If we're on the deleted strategy page, go to portfolio
                    if st.session_state.current_page == strategy_name:
                        st.session_state.current_page = "Portfolio"
                    st.rerun()

    return st.session_state.current_page


def metric_card(title, value, delta=None, delta_color="normal"):
    """Create a metric card"""
    st.metric(label=title, value=value, delta=delta, delta_color=delta_color)


def stats_table_with_charts(stats_dict, equity_data, trades_data):
    """Create statistics tables with chart buttons in three grids"""

    # Define key metrics in the first table
    first_table_metrics = [
        ("Total Return", "tr"),
        ("Sharpe Ratio", "sharpe"),
        ("Max Drawdown", "drawdown"),
        ("Win Rate %", "winrate"),
        ("Profit Factor", "pf"),
        ("Calmar Ratio", "cr"),
        ("Recovery Factor", "rf"),
        ("Expectancy", "ex"),
        ("Average Win", "aw"),
        ("Average Loss", "al"),
    ]
    key_metric_names = [name for name, _ in first_table_metrics]

    # Split stats_dict into key_stats and other_stats
    key_stats = {k: v for k, v in stats_dict.items() if k in key_metric_names}
    other_stats = {k: v for k, v in stats_dict.items() if k not in key_metric_names}

    # Function to create and format stats dataframe
    def format_stats_df(stats):
        stats_df = pd.DataFrame([{"Metric": k, "Value": v} for k, v in stats.items()])
        for idx, row in stats_df.iterrows():
            metric = row["Metric"]
            value = row["Value"]
            if "%" in metric:
                stats_df.at[idx, "Value"] = f"{value:.2f}%"
            elif "$" in str(value) or "Return" in metric or "Drawdown" in metric:
                stats_df.at[idx, "Value"] = f"${value:,.2f}"
            elif (
                "Trades" in metric or "trades" in metric or "Max Consecutive" in metric
            ):
                stats_df.at[idx, "Value"] = int(value)
            elif isinstance(value, float):
                stats_df.at[idx, "Value"] = f"{value:.2f}"
            else:
                stats_df.at[idx, "Value"] = str(value)
        return stats_df

    # Create three columns
    col1, col2, col3 = st.columns(3)

    with col1:
        st.dataframe(
            format_stats_df(key_stats), use_container_width=True, hide_index=True
        )

    with col2:
        st.dataframe(
            format_stats_df(other_stats), use_container_width=True, hide_index=True
        )

    # Define key metrics in the first table
    chart_metrics = [
        ("Sharpe Ratio", "sharpe"),
        ("Max Drawdown", "drawdown"),
        ("Win Rate %", "winrate"),
        ("Profit Factor", "pf"),
    ]
    with col3:
        st.write("**📊 View Charts**")
        for metric_name, metric_key in chart_metrics:
            if st.button(f"📈 {metric_name}", key=f"chart_{metric_key}"):
                show_metric_chart_modal(
                    metric_name, equity_data, trades_data, stats_dict
                )


@st.dialog("Metric Chart")
def show_metric_chart_modal(metric_name, equity_data, trades_data, stats_dict):
    """Show metric chart in modal"""
    fig = None

    try:
        if metric_name == "Max Drawdown":
            # Create drawdown chart
            if not equity_data.empty and "equity" in equity_data.columns:
                fig = ChartGenerator.create_drawdown_chart(
                    equity_data, f"{metric_name} Over Time"
                )
            else:
                st.error("Equity data not available for drawdown chart")
                return

        elif metric_name == "Sharpe Ratio":
            # Calculate cumulative Sharpe Ratio from equity curve
            if not equity_data.empty and "equity" in equity_data.columns:
                try:
                    equity_data_copy = equity_data.copy()

                    # Ensure we have datetime index or column
                    if "datetime" in equity_data_copy.columns:
                        equity_data_copy = equity_data_copy.set_index("datetime")
                    elif "entry_time" in equity_data_copy.columns:
                        equity_data_copy = equity_data_copy.set_index("entry_time")

                    # Sort by date to ensure proper time series
                    equity_data_copy = equity_data_copy.sort_index()

                    # Calculate daily returns from equity curve
                    equity_data_copy["daily_returns"] = equity_data_copy[
                        "equity"
                    ].pct_change()

                    # Remove NaN and infinite values
                    daily_returns = (
                        equity_data_copy["daily_returns"]
                        .replace([np.inf, -np.inf], np.nan)
                        .dropna()
                    )

                    if len(daily_returns) < 2:
                        st.error(
                            "Insufficient data points for Sharpe Ratio calculation"
                        )
                        return

                    # Calculate cumulative Sharpe Ratio
                    min_periods = 2
                    cumulative_mean = daily_returns.expanding(
                        min_periods=min_periods
                    ).mean()
                    cumulative_std = daily_returns.expanding(
                        min_periods=min_periods
                    ).std()
                    cumulative_sharpe = (cumulative_mean / cumulative_std) * (252**0.5)
                    cumulative_sharpe = (
                        cumulative_sharpe.replace([np.inf, -np.inf], np.nan)
                        .clip(-5, 5)
                        .dropna()
                    )

                    if len(cumulative_sharpe) == 0:
                        st.error("Unable to calculate meaningful Sharpe Ratio values")
                        return

                    # Create timeline chart with proper datetime index
                    fig = ChartGenerator.create_metric_timeline_chart(
                        cumulative_sharpe,
                        "Cumulative Sharpe Ratio",
                        f"{metric_name} Over Time",
                    )

                except Exception as e:
                    st.error(f"Error calculating Sharpe Ratio: {str(e)}")
                    return
            else:
                st.error(
                    "Equity data with 'equity' column not available for Sharpe Ratio chart"
                )
                return

        elif metric_name == "Win Rate %":
            # Create win rate chart from trades data
            if not trades_data.empty:
                # Filter closed trades
                closed_trades = trades_data[trades_data.get("is_closed", True)]

                if not closed_trades.empty:
                    # Try different possible column names for PnL
                    pnl_col = None
                    if "net_pnl" in closed_trades.columns:
                        pnl_col = "net_pnl"
                    elif "pnl" in closed_trades.columns:
                        pnl_col = "pnl"
                    elif "trade_pnl" in closed_trades.columns:
                        pnl_col = "trade_pnl"

                    if pnl_col:
                        # Calculate cumulative win rate over time
                        closed_trades = closed_trades.copy()
                        closed_trades["is_winner"] = closed_trades[pnl_col] > 0
                        closed_trades["cumulative_winrate"] = (
                            closed_trades["is_winner"].expanding().mean() * 100
                        )

                        # Create timeline chart
                        winrate_data = pd.Series(
                            closed_trades["cumulative_winrate"].values,
                            index=range(len(closed_trades)),
                        )
                        fig = ChartGenerator.create_metric_timeline_chart(
                            winrate_data,
                            "Cumulative Win Rate (%)",
                            f"{metric_name} Over Time",
                        )
                    else:
                        st.error("No PnL data found for Win Rate calculation")
                        return
                else:
                    st.error("No closed trades available for Win Rate chart")
                    return
            else:
                st.error("Trades data not available for Win Rate chart")
                return

        elif metric_name == "Profit Factor":
            # Create profit factor chart from trades data
            if not trades_data.empty:
                # Filter closed trades
                closed_trades = trades_data[trades_data.get("is_closed", True)]

                if not closed_trades.empty:
                    # Try different possible column names for PnL
                    pnl_col = None
                    if "net_pnl" in closed_trades.columns:
                        pnl_col = "net_pnl"
                    elif "pnl" in closed_trades.columns:
                        pnl_col = "pnl"
                    elif "trade_pnl" in closed_trades.columns:
                        pnl_col = "trade_pnl"

                    if pnl_col:
                        # Calculate cumulative profit factor over time
                        closed_trades = closed_trades.copy()
                        closed_trades["gross_profit"] = (
                            closed_trades[pnl_col]
                            .where(closed_trades[pnl_col] > 0, 0)
                            .cumsum()
                        )
                        closed_trades["gross_loss"] = abs(
                            closed_trades[pnl_col]
                            .where(closed_trades[pnl_col] < 0, 0)
                            .cumsum()
                        )
                        closed_trades["profit_factor"] = closed_trades[
                            "gross_profit"
                        ] / closed_trades["gross_loss"].replace(0, 1)

                        # Create timeline chart
                        pf_data = pd.Series(
                            closed_trades["profit_factor"].values,
                            index=range(len(closed_trades)),
                        )
                        fig = ChartGenerator.create_metric_timeline_chart(
                            pf_data,
                            "Cumulative Profit Factor",
                            f"{metric_name} Over Time",
                        )
                    else:
                        st.error("No PnL data found for Profit Factor calculation")
                        return
                else:
                    st.error("No closed trades available for Profit Factor chart")
                    return
            else:
                st.error("Trades data not available for Profit Factor chart")
                return

        # Display the chart
        if fig:
            st.plotly_chart(fig, use_container_width=True)

            # Show current metric value
            if metric_name in stats_dict:
                st.metric(f"Current {metric_name}", f"{stats_dict[metric_name]:.2f}")
        else:
            st.error(f"Unable to generate chart for {metric_name}")

    except Exception as e:
        st.error(f"Error generating {metric_name} chart: {str(e)}")
        st.write("Debug info:")
        st.write(
            f"Equity data columns: {list(equity_data.columns) if not equity_data.empty else 'Empty'}"
        )
        st.write(
            f"Trades data columns: {list(trades_data.columns) if not trades_data.empty else 'Empty'}"
        )
        st.write(f"Stats dict keys: {list(stats_dict.keys())}")


def strategy_selector(strategies, key_suffix=""):
    """Strategy selection widget"""
    if not strategies:
        st.warning("No strategies loaded")
        return []

    selected_strategies = st.multiselect(
        "Select Strategies:",
        options=list(strategies.keys()),
        default=list(strategies.keys()),
        key=f"strategy_selector_{key_suffix}",
    )

    return selected_strategies


def date_range_selector(strategies, key_suffix=""):
    """Date range selection widget"""
    if not strategies:
        return None

    # Find earliest date across all strategies
    min_date = datetime.now()
    for strategy_data in strategies.values():
        if not strategy_data["data"].empty:
            strategy_min = strategy_data["data"]["entry_time"].min()
            if strategy_min < min_date:
                min_date = strategy_min

    # Date selector
    col1, col2 = st.columns(2)
    with col1:
        start_date = st.date_input(
            "Start Date:",
            value=min_date.date(),
            min_value=min_date.date(),
            key=f"start_date_{key_suffix}",
        )

    with col2:
        end_date = st.date_input(
            "End Date:",
            value=datetime.now().date(),
            min_value=min_date.date(),
            key=f"end_date_{key_suffix}",
        )

    return pd.Timestamp(start_date)


def format_currency(value):
    """Format currency values"""
    if pd.isna(value):
        return "N/A"
    return f"${value:,.2f}"


def format_percentage(value):
    """Format percentage values"""
    if pd.isna(value):
        return "N/A"
    return f"{value:.2f}%"


def create_summary_cards(summary_stats):
    """Create summary metric cards"""
    col1, col2, col3, col4, col5 = st.columns(5)

    with col1:
        metric_card(
            "Total Return",
            format_currency(summary_stats.get("Total Return", 0)),
            delta=f"{summary_stats.get('Total Return %', 0):.2f}%",
        )

    with col2:
        win_rate = summary_stats.get("Win Rate %", summary_stats.get("win_rate", 0))
        metric_card("Win Rate", format_percentage(win_rate))

    with col3:
        profit_factor = summary_stats.get(
            "Profit Factor", summary_stats.get("profit_factor", 0)
        )
        metric_card("Profit Factor", f"{profit_factor:.2f}")

    with col4:
        sharpe_ratio = summary_stats.get(
            "Sharpe Ratio", summary_stats.get("Sharpe Ratio", 0)
        )
        metric_card("Sharpe Ratio", f"{sharpe_ratio:.2f}")

    with col5:
        metric_card(
            "Max Drawdown",
            format_currency(summary_stats.get("Max Drawdown", 0)),
            delta=f"{summary_stats.get('Max Drawdown %', 0):.2f}%",
        )
