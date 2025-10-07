import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
from modules.calculations import PortfolioCalculations, StrategyCalculations
from modules.charts import ChartGenerator
from modules.ui_components import (
    create_summary_cards,
    metric_card,
    stats_table_with_charts,
    strategy_selector,
    date_range_selector,
    format_currency,
)


class PortfolioPage:
    def __init__(self, initial_balance):
        self.portfolio_data = None
        self.portfolio_metrics = None
        self.selected_strategies = []
        self.start_date = None
        self.initial_balance = initial_balance

    def render(self):
        """Render portfolio analysis page"""

        if not st.session_state.strategies:
            st.title("📊 Portfolio Analysis Dashboard")
            st.info("🔍 Upload strategy CSV files to start portfolio analysis.")
            st.markdown(
                """
            ### How to use Portfolio Analysis:
            1. **Upload Strategy Files**: Use the upload section at the top to load your CSV files
            2. **Select Strategies**: Choose which strategies to include in your portfolio
            3. **Set Date Range**: Choose the analysis period
            4. **View Results**: Analyze combined performance across all tabs
            """
            )
            return

        # Strategy and date selection
        self._render_selection_controls()

        if not self.selected_strategies:
            st.warning("⚠️ Please select at least one strategy to analyze.")
            return

        # Calculate portfolio data
        self._calculate_portfolio_data()

        if self.portfolio_data is None or self.portfolio_data.empty:
            st.error(
                "❌ Unable to calculate portfolio data. Please check your selections."
            )
            return

        # Create tabs for portfolio analysis
        tab1, tab2, tab3, tab4, tab5 = st.tabs(
            [
                "📈 Portfolio Summary",
                "💹 Combined Equity Curves",
                "📊 Portfolio Statistics",
                "📋 All Trades",
                "🔍 Strategy Comparison",
            ]
        )

        with tab1:
            self._render_summary_tab()

        with tab2:
            self._render_equity_tab()

        with tab3:
            self._render_statistics_tab()

        with tab4:
            self._render_trades_tab()

        with tab5:
            self._render_comparison_tab()

    def _render_selection_controls(self):
        """Render strategy and date selection controls"""
        st.subheader("📊 Portfolio Analysis")

        col1, col2 = st.columns([2, 1])

        with col1:
            # Strategy selection
            self.selected_strategies = strategy_selector(
                st.session_state.strategies, key_suffix="portfolio"
            )

        with col2:
            # Date range selector
            self.start_date = date_range_selector(
                st.session_state.strategies, key_suffix="portfolio"
            )

    def _calculate_portfolio_data(self):
        """Calculate portfolio data based on selections"""
        if not self.selected_strategies:
            return

        # Filter strategies based on selection
        selected_data = {
            name: data
            for name, data in st.session_state.strategies.items()
            if name in self.selected_strategies
        }

        # Calculate combined portfolio
        self.portfolio_data, _ = PortfolioCalculations.combine_strategies(
            selected_data, self.initial_balance, self.start_date
        )

        # Fix: Calculate metrics correctly using the new method
        if self.portfolio_data is not None and not self.portfolio_data.empty:
            all_trades = PortfolioCalculations.combine_all_trades(
                selected_data, self.start_date
            )
            self.portfolio_metrics = PortfolioCalculations.calculate_portfolio_metrics(
                self.portfolio_data, all_trades, self.initial_balance
            )

    def _render_summary_tab(self):
        """Render portfolio summary tab"""
        st.subheader("📊 Portfolio Performance Summary")

        # Summary cards
        create_summary_cards(self.portfolio_metrics)

        st.divider()

        # Key metrics comparison (left: portfolio metrics; right: sunburst chart)
        col1, col2 = st.columns([2, 3])

        with col1:
            st.subheader("🎯 Portfolio Metrics")
            metrics_data = []
            for metric, value in self.portfolio_metrics.items():
                if isinstance(value, (int, float)):
                    if "%" in metric:
                        formatted_value = f"{value:.2f}%"
                    elif "Return" in metric or "Drawdown" in metric:
                        formatted_value = format_currency(value)
                    elif "Trades" in metric:
                        formatted_value = value
                    else:
                        formatted_value = f"{value:.2f}"
                else:
                    formatted_value = str(value)

                metrics_data.append({"Metric": metric, "Value": formatted_value})

            metrics_df = pd.DataFrame(metrics_data)

            # Calculate height: 35px per row + 40 for header/padding
            table_height = len(metrics_df) * 35 + 37

            st.dataframe(
                metrics_df,
                use_container_width=True,
                hide_index=True,
                height=table_height,
            )

        with col2:
            sunburst_data = []
            # Iterate through each selected strategy.
            for strategy in self.selected_strategies:
                strategy_data = st.session_state.strategies.get(strategy, {})
                equity_curve = strategy_data.get("equity_curve")

                # Check if the equity curve is available and non-empty.
                if equity_curve is None or equity_curve.empty:
                    gross_profit = 0
                    gross_loss = 0
                else:
                    # Optionally filter the equity data by the start date.
                    filtered_equity = equity_curve.copy()
                    if self.start_date:
                        filtered_equity = filtered_equity[
                            filtered_equity["datetime"] >= self.start_date
                        ]
                    if filtered_equity.empty:
                        gross_profit = 0
                        gross_loss = 0
                    else:
                        # Compute differences in the cumulative PnL.
                        pnl_diff = filtered_equity["cumulative_pnl"].diff().fillna(0)
                        gross_profit = pnl_diff[pnl_diff > 0].sum()
                        # Sum losses and convert to positive value.
                        gross_loss = -pnl_diff[pnl_diff < 0].sum()

                # Append both profit and loss data, ensuring values are non-negative.
                sunburst_data.append(
                    {
                        "Category": "Gross Profit",
                        "Strategy": strategy,
                        "Value": gross_profit,
                    }
                )
                sunburst_data.append(
                    {
                        "Category": "Gross Loss",
                        "Strategy": strategy,
                        "Value": gross_loss,
                    }
                )

            sunburst_df = pd.DataFrame(sunburst_data)

            # Only render the chart if there is data.
            if sunburst_df["Value"].sum() > 0:
                fig = px.sunburst(
                    sunburst_df,
                    path=["Category", "Strategy"],
                    values="Value",
                    color="Category",
                    color_discrete_map={"Gross Profit": "green", "Gross Loss": "red"},
                    title="Strategy Contribution: Profit vs Loss",
                    height=500,  # Set a larger chart height
                )
                # Update hover label alignment and margins.
                fig.update_layout(
                    hoverlabel=dict(align="left"),
                    margin=dict(t=50, l=0, r=0, b=0),
                )
                # Add percentage in the label, and add light borders for the sunburst slices.
                fig.update_traces(
                    textinfo="label+percent entry",
                    texttemplate="%{label}<br>%{percentEntry:.2%}",
                    hovertemplate="<b>%{label}</b><br>Value: %{value}<br>Contribution: %{percentEntry:.2%}<br><extra></extra>",  # 2 decimals in hover
                    marker=dict(line=dict(color="lightgrey", width=1)),
                )
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No profit/loss data available for the sunburst chart.")

        # Key metrics comparison (next section)
        col1, col2 = st.columns(2)

        with col1:
            # Portfolio vs individual strategies performance
            st.subheader("⚖️ Performance Comparison")
            comparison_data = []

            for strategy_name in self.selected_strategies:
                strategy_data = st.session_state.strategies[strategy_name]
                equity_curve = strategy_data["equity_curve"]

                if not equity_curve.empty and self.start_date:
                    filtered_equity = equity_curve[
                        equity_curve["datetime"] >= self.start_date
                    ]
                    if not filtered_equity.empty:
                        strategy_return = (
                            filtered_equity["cumulative_pnl"].iloc[-1]
                            - filtered_equity["cumulative_pnl"].iloc[0]
                        )
                        strategy_return_pct = (
                            strategy_return / self.initial_balance
                        ) * 100
                    else:
                        strategy_return = 0
                        strategy_return_pct = 0
                else:
                    strategy_return = (
                        equity_curve["cumulative_pnl"].iloc[-1]
                        if not equity_curve.empty
                        else 0
                    )
                    strategy_return_pct = (strategy_return / self.initial_balance) * 100

                comparison_data.append(
                    {
                        "Strategy": strategy_name,
                        "Return": format_currency(strategy_return),
                        "Return %": f"{strategy_return_pct:.2f}%",
                    }
                )

            # Add portfolio row
            comparison_data.append(
                {
                    "Strategy": "📊 PORTFOLIO",
                    "Return": format_currency(
                        self.portfolio_metrics.get("Total Return", 0)
                    ),
                    "Return %": f"{self.portfolio_metrics.get('Total Return %', 0):.2f}%",
                }
            )

            comparison_df = pd.DataFrame(comparison_data)
            st.dataframe(
                comparison_df,
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Strategy": st.column_config.TextColumn("Strategy", width="medium"),
                    "Return": st.column_config.TextColumn("Return ($)", width="small"),
                    "Return %": st.column_config.TextColumn("Return %", width="small"),
                },
            )

        with col2:
            st.subheader("📈 Strategy Contribution")
            contribution_data = []

            # First loop: calculate aggregated totals and per-strategy stats
            total_gross_profit = 0
            total_gross_loss = 0
            strategy_stats = {}

            for strategy in self.selected_strategies:
                strategy_data = st.session_state.strategies.get(strategy, {})
                equity_curve = strategy_data.get("equity_curve")

                if equity_curve is None or equity_curve.empty:
                    gross_profit = 0
                    gross_loss = 0
                else:
                    filtered_equity = equity_curve.copy()
                    if self.start_date:
                        filtered_equity = filtered_equity[
                            filtered_equity["datetime"] >= self.start_date
                        ]
                    if filtered_equity.empty:
                        gross_profit = 0
                        gross_loss = 0
                    else:
                        pnl_diff = filtered_equity["cumulative_pnl"].diff().fillna(0)
                        gross_profit = pnl_diff[pnl_diff > 0].sum()
                        gross_loss = -pnl_diff[
                            pnl_diff < 0
                        ].sum()  # Ensure a non-negative value

                net_return = gross_profit - gross_loss
                total_gross_profit += gross_profit
                total_gross_loss += gross_loss

                strategy_stats[strategy] = {
                    "Gross Profit": gross_profit,
                    "Gross Loss": gross_loss,
                    "Net Return": net_return,
                }

            # Second loop: Build table rows with percentage contributions
            for strategy in self.selected_strategies:
                stats = strategy_stats.get(
                    strategy, {"Gross Profit": 0, "Gross Loss": 0, "Net Return": 0}
                )
                gross_profit = stats["Gross Profit"]
                gross_loss = stats["Gross Loss"]
                net_return = stats["Net Return"]

                profit_pct = (
                    (gross_profit / total_gross_profit * 100)
                    if total_gross_profit != 0
                    else 0
                )
                loss_pct = (
                    (gross_loss / total_gross_loss * 100)
                    if total_gross_loss != 0
                    else 0
                )

                contribution_data.append(
                    {
                        "Strategy": strategy,
                        "Gross Profit": format_currency(gross_profit),
                        "Profit %": f"{profit_pct:.2f}%",
                        "Gross Loss": format_currency(gross_loss),
                        "Loss %": f"{loss_pct:.2f}%",
                        "Net Return": format_currency(net_return),
                    }
                )

            portfolio_net_return = total_gross_profit - total_gross_loss
            contribution_data.append(
                {
                    "Strategy": "📊 PORTFOLIO",
                    "Gross Profit": format_currency(total_gross_profit),
                    "Profit %": "100.00%" if total_gross_profit != 0 else "0.00%",
                    "Gross Loss": format_currency(total_gross_loss),
                    "Loss %": "100.00%" if total_gross_loss != 0 else "0.00%",
                    "Net Return": format_currency(portfolio_net_return),
                }
            )

            if contribution_data:
                contrib_df = pd.DataFrame(contribution_data)
                st.dataframe(contrib_df, use_container_width=True, hide_index=True)

    def _render_equity_tab(self):
        """Render combined equity curves tab"""
        st.subheader("💹 Combined Equity Curves")

        if self.portfolio_data.empty:
            st.warning("No portfolio data available")
            return

        # Main portfolio equity chart
        portfolio_chart = ChartGenerator.create_portfolio_equity_chart(
            self.portfolio_data,
            self.initial_balance,
            "Portfolio & Individual Strategy Equity Curves",
        )
        st.plotly_chart(portfolio_chart, use_container_width=True)

        # Portfolio statistics
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            metric_card(
                "Portfolio Starting Value",
                format_currency(self.initial_balance),
            )

        with col2:
            final_portfolio_value = (
                self.portfolio_data["Portfolio_Equity"].iloc[-1]
                if not self.portfolio_data.empty
                else 0
            )
            metric_card(
                "Portfolio Final Value",
                format_currency(final_portfolio_value),
                delta=f"{(final_portfolio_value - self.initial_balance):.2f}$",
            )

        with col3:
            max_portfolio_value = (
                self.portfolio_data["Portfolio_Equity"].max()
                if not self.portfolio_data.empty
                else 0
            )
            metric_card("Portfolio Peak Value", format_currency(max_portfolio_value))

        with col4:
            portfolio_drawdown = PortfolioCalculations._calculate_max_drawdown(
                self.portfolio_data["Portfolio_Equity"]
            )
            metric_card(
                "Portfolio Max Drawdown",
                format_currency(portfolio_drawdown),
                delta=f"{(portfolio_drawdown / self.initial_balance) * 100:.2f}%",
            )

        # Individual strategy performance in portfolio
        st.subheader("📊 Individual Strategy Performance")

        strategy_performance = []
        for strategy_name in self.selected_strategies:
            if strategy_name in self.portfolio_data.columns:
                strategy_col = self.portfolio_data[strategy_name]
                final_value = self.initial_balance + strategy_col.iloc[-1]
                max_value = (self.initial_balance + strategy_col).max()
                min_value = (self.initial_balance + strategy_col).min()

                strategy_performance.append(
                    {
                        "Strategy": strategy_name,
                        "Final Equity": format_currency(final_value),
                        "Peak Equity": format_currency(max_value),
                        "Lowest Equity": format_currency(min_value),
                        "Return %": f"{((final_value - self.initial_balance) / self.initial_balance) * 100:.2f}%",
                    }
                )

        if strategy_performance:
            perf_df = pd.DataFrame(strategy_performance)
            st.dataframe(perf_df, use_container_width=True, hide_index=True)

    def _render_statistics_tab(self):
        """Render portfolio statistics tab"""
        st.subheader("📊 Portfolio Statistics")

        # Calculate detailed portfolio metrics
        all_trades = PortfolioCalculations.combine_all_trades(
            {
                name: st.session_state.strategies[name]
                for name in self.selected_strategies
            },
            self.start_date,
        )

        # Calculate advanced metrics for portfolio
        if not self.portfolio_data.empty:
            portfolio_equity_curve = pd.DataFrame(
                {
                    "datetime": self.portfolio_data["datetime"],
                    "equity": self.portfolio_data["Portfolio_Equity"],
                    "cumulative_pnl": self.portfolio_data["Portfolio_PnL"],
                    "trade_pnl": self.portfolio_data["Portfolio_PnL"].diff().fillna(0),
                }
            )

            advanced_metrics = StrategyCalculations.calculate_advanced_metrics(
                portfolio_equity_curve, all_trades, self.initial_balance
            )

            # Combine with basic portfolio metrics
            all_portfolio_metrics = {**self.portfolio_metrics, **advanced_metrics}

            # Statistics table with charts
            stats_table_with_charts(
                all_portfolio_metrics, portfolio_equity_curve, all_trades
            )

        # Risk analysis
        st.subheader("🎯 Portfolio Risk Analysis")

        col1, col2 = st.columns([2, 5])

        with col1:
            st.markdown(
                "<p style='font-size:20px;'>Diversification Benefits</p>",
                unsafe_allow_html=True,
            )

            # Calculate individual strategy volatilities
            individual_volatilities = []
            for strategy_name in self.selected_strategies:
                strategy_data = st.session_state.strategies[strategy_name]
                if not strategy_data["equity_curve"].empty:
                    returns = strategy_data["equity_curve"]["trade_pnl"].fillna(0)
                    volatility = returns.std() if len(returns) > 1 else 0
                    individual_volatilities.append(volatility)

            if individual_volatilities and not self.portfolio_data.empty:
                avg_individual_vol = sum(individual_volatilities) / len(
                    individual_volatilities
                )
                portfolio_returns = (
                    self.portfolio_data["Portfolio_PnL"].diff().fillna(0)
                )
                portfolio_vol = (
                    portfolio_returns.std() if len(portfolio_returns) > 1 else 0
                )

                diversification_ratio = (
                    avg_individual_vol / portfolio_vol if portfolio_vol != 0 else 0
                )

                st.write(
                    f"• Average Individual Strategy Volatility: ${avg_individual_vol:.2f}"
                )
                st.write(f"• Portfolio Volatility: ${portfolio_vol:.2f}")
                st.write(f"• Diversification Ratio: {diversification_ratio:.2f}")

                if diversification_ratio > 1:
                    st.success("✅ Portfolio benefits from diversification")
                else:
                    st.warning("⚠️ Limited diversification benefit")

        with col2:
            st.markdown(
                "<p style='font-size:20px;'>Strategy Correlations</p>",
                unsafe_allow_html=True,
            )
            if len(self.selected_strategies) > 1:
                # Calculate correlation matrix
                correlation_data = {}
                for strategy_name in self.selected_strategies:
                    if strategy_name in self.portfolio_data.columns:
                        returns = self.portfolio_data[strategy_name].diff().fillna(0)
                        correlation_data[strategy_name] = returns

                if len(correlation_data) > 1:
                    corr_df = pd.DataFrame(correlation_data)
                    correlation_matrix = corr_df.corr()

                    # Display correlation matrix
                    st.dataframe(correlation_matrix.round(3), use_container_width=True)

                    # Average correlation
                    avg_correlation = correlation_matrix.values[
                        ~pd.DataFrame(correlation_matrix.values).isnull().values
                    ].mean()
                    st.write(f"• Average Strategy Correlation: {avg_correlation:.3f}")

    def _render_trades_tab(self):
        """Render all trades tab"""
        st.subheader("📋 All Portfolio Trades")

        # Combine all trades
        all_trades = PortfolioCalculations.combine_all_trades(
            {
                name: st.session_state.strategies[name]
                for name in self.selected_strategies
            },
            self.start_date,
        )

        if all_trades.empty:
            st.warning("No trades found for selected strategies and date range")
            return

        # Trade filters
        col1, col2, col3, col4 = st.columns(4)

        with col1:
            trade_status = st.selectbox(
                "Filter by Status:",
                ["All", "Closed", "Open"],
                key="portfolio_trade_status",
            )

        with col2:
            strategies = all_trades["strategy"].unique()
            selected_strategy = st.selectbox(
                "Filter by Strategy:",
                ["All"] + list(strategies),
                key="portfolio_strategy_filter",
            )

        with col3:
            symbols = all_trades["symbol"].unique()
            selected_symbol = st.selectbox(
                "Filter by Symbol:",
                ["All"] + list(symbols),
                key="portfolio_symbol_filter",
            )

        with col4:
            order_types = all_trades["order_type"].unique()
            selected_order_type = st.selectbox(
                "Filter by Order Type:",
                ["All"] + list(order_types),
                key="portfolio_order_type_filter",
            )

        # Apply filters
        filtered_trades = all_trades.copy()

        if trade_status == "Closed":
            filtered_trades = filtered_trades[filtered_trades["is_closed"]]
        elif trade_status == "Open":
            filtered_trades = filtered_trades[~filtered_trades["is_closed"]]

        if selected_strategy != "All":
            filtered_trades = filtered_trades[
                filtered_trades["strategy"] == selected_strategy
            ]

        if selected_symbol != "All":
            filtered_trades = filtered_trades[
                filtered_trades["symbol"] == selected_symbol
            ]

        if selected_order_type != "All":
            filtered_trades = filtered_trades[
                filtered_trades["order_type"] == selected_order_type
            ]

        # Display trade count and summary
        st.write(f"**Showing {len(filtered_trades)} of {len(all_trades)} trades**")

        if not filtered_trades.empty:
            # Trade summary
            col1, col2, col3, col4 = st.columns(4)

            with col1:
                st.metric("Total Trades", len(filtered_trades))

            with col2:
                closed_trades = filtered_trades[filtered_trades["is_closed"]]
                total_pnl = (
                    closed_trades["net_pnl"].sum() if not closed_trades.empty else 0
                )
                st.metric("Total P&L", format_currency(total_pnl))

            with col3:
                winning_trades = (
                    len(closed_trades[closed_trades["net_pnl"] > 0])
                    if not closed_trades.empty
                    else 0
                )
                st.metric("Winning Trades", winning_trades)

            with col4:
                losing_trades = (
                    len(closed_trades[closed_trades["net_pnl"] < 0])
                    if not closed_trades.empty
                    else 0
                )
                st.metric("Losing Trades", losing_trades)

        # Format and display trades
        display_trades = filtered_trades.copy()

        # Format datetime columns
        display_trades["entry_time"] = display_trades["entry_time"].dt.strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        display_trades["exit_time"] = display_trades["exit_time"].dt.strftime(
            "%Y-%m-%d %H:%M:%S"
        )
        display_trades.loc[
            display_trades["exit_time"].str.contains("NaT"), "exit_time"
        ] = "Open"

        # Format numeric columns
        numeric_columns = [
            "entry_price",
            "exit_price",
            "commission",
            "swap",
            "pnl_usd",
            "net_pnl",
        ]
        for col in numeric_columns:
            if col in display_trades.columns:
                display_trades[col] = display_trades[col].apply(
                    lambda x: f"{x:.5f}" if pd.notna(x) and x != 0 else "0.00000"
                )

        # Display trades table
        st.dataframe(
            display_trades,
            use_container_width=True,
            hide_index=True,
            column_config={
                "strategy": st.column_config.TextColumn("Strategy", width="medium"),
                "net_pnl": st.column_config.NumberColumn("Net P&L", format="$%.2f"),
                "pnl_usd": st.column_config.NumberColumn("P&L USD", format="$%.2f"),
            },
        )

        # Download button
        csv = filtered_trades.to_csv(index=False)
        st.download_button(
            label="📥 Download Portfolio Trades",
            data=csv,
            file_name=f"portfolio_trades_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
        )

    def _render_comparison_tab(self):
        """Render strategy comparison tab"""
        st.subheader("🔍 Strategy Comparison")

        if len(self.selected_strategies) < 2:
            st.toast("Select at least 2 strategies to see comparison")
            return

        # Calculate metrics for each strategy
        comparison_data = []

        for strategy_name in self.selected_strategies:
            strategy_data = st.session_state.strategies[strategy_name]
            trades_df = strategy_data["data"]
            equity_curve = strategy_data["equity_curve"]

            # Filter by date if specified
            if self.start_date and not equity_curve.empty:
                equity_curve = equity_curve[equity_curve["datetime"] >= self.start_date]
                trades_df = trades_df[trades_df["entry_time"] >= self.start_date]

            # Calculate metrics
            if not equity_curve.empty and not trades_df.empty:
                summary_stats = StrategyCalculations.calculate_advanced_metrics(
                    equity_curve, trades_df, self.initial_balance
                )

                comparison_data.append(
                    {
                        "Strategy": strategy_name,
                        "Total Return": summary_stats.get("Total Return", 0),
                        "Total Return %": summary_stats.get("Total Return %", 0),
                        "Max Drawdown %": summary_stats.get("Max Drawdown %", 0),
                        "Sharpe Ratio": summary_stats.get("Sharpe Ratio", 0),
                        "Win Rate %": summary_stats.get("Win Rate %", 0),
                        "Profit Factor": summary_stats.get("Profit Factor", 0),
                        "Total Trades": summary_stats.get("Total Trades", 0),
                        "Expectancy": summary_stats.get("Expectancy", 0),
                    }
                )

        if comparison_data:
            # Create comparison dataframe
            comparison_df = pd.DataFrame(comparison_data)

            # Format the dataframe for display
            display_df = comparison_df.copy()
            for col in ["Total Return", "Expectancy"]:
                if col in display_df.columns:
                    display_df[col] = display_df[col].apply(lambda x: f"${x:,.2f}")

            for col in ["Total Return %", "Max Drawdown %", "Win Rate %"]:
                if col in display_df.columns:
                    display_df[col] = display_df[col].apply(lambda x: f"{x:.2f}%")

            for col in ["Sharpe Ratio", "Profit Factor"]:
                if col in display_df.columns:
                    display_df[col] = display_df[col].apply(lambda x: f"{x:.2f}")

            display_df["Total Trades"] = display_df["Total Trades"].apply(
                lambda x: f"{int(x):,}"
            )

            # Display comparison table
            st.dataframe(display_df, use_container_width=True, hide_index=True)

            # Best performer in each category
            st.subheader("🏆 Best Performers")

            col1, col2, col3 = st.columns(3)

            with col1:
                best_return_idx = comparison_df["Total Return %"].idxmax()
                best_return_strategy = comparison_df.loc[best_return_idx, "Strategy"]
                best_return_value = comparison_df.loc[best_return_idx, "Total Return %"]
                st.success(
                    f"**Highest Return:** {best_return_strategy} ({best_return_value:.2f}%)"
                )

                best_sharpe_idx = comparison_df["Sharpe Ratio"].idxmax()
                best_sharpe_strategy = comparison_df.loc[best_sharpe_idx, "Strategy"]
                best_sharpe_value = comparison_df.loc[best_sharpe_idx, "Sharpe Ratio"]
                st.info(
                    f"**Best Sharpe Ratio:** {best_sharpe_strategy} ({best_sharpe_value:.2f})"
                )

            with col2:
                best_winrate_idx = comparison_df["Win Rate %"].idxmax()
                best_winrate_strategy = comparison_df.loc[best_winrate_idx, "Strategy"]
                best_winrate_value = comparison_df.loc[best_winrate_idx, "Win Rate %"]
                st.success(
                    f"**Highest Win Rate:** {best_winrate_strategy} ({best_winrate_value:.2f}%)"
                )

                best_pf_idx = comparison_df["Profit Factor"].idxmax()
                best_pf_strategy = comparison_df.loc[best_pf_idx, "Strategy"]
                best_pf_value = comparison_df.loc[best_pf_idx, "Profit Factor"]
                st.info(
                    f"**Best Profit Factor:** {best_pf_strategy} ({best_pf_value:.2f})"
                )

            with col3:
                best_dd_idx = comparison_df[
                    "Max Drawdown %"
                ].idxmax()  # Maximum drawdown is best(they are all negative!)
                best_dd_strategy = comparison_df.loc[best_dd_idx, "Strategy"]
                best_dd_value = comparison_df.loc[best_dd_idx, "Max Drawdown %"]
                st.success(
                    f"**Lowest Drawdown:** {best_dd_strategy} ({best_dd_value:.2f}%)"
                )

                most_trades_idx = comparison_df["Total Trades"].idxmax()
                most_trades_strategy = comparison_df.loc[most_trades_idx, "Strategy"]
                most_trades_value = comparison_df.loc[most_trades_idx, "Total Trades"]
                st.info(
                    f"**Most Active:** {most_trades_strategy} ({int(most_trades_value):,} trades)"
                )
