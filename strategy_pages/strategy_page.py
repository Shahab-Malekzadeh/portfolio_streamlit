import streamlit as st
import pandas as pd
from modules.calculations import StrategyCalculations
from modules.charts import ChartGenerator
from modules.ui_components import (
    create_summary_cards,
    metric_card,
    stats_table_with_charts,
)
from modules.data_handler import DataHandler


class StrategyPage:
    def __init__(self, strategy_name, initial_balance):
        self.strategy_name = strategy_name
        self.strategy_data = st.session_state.strategies.get(strategy_name)
        self.initial_balance = initial_balance

    def render(self):
        """Render strategy analysis page"""
        if not self.strategy_data:
            st.error(f"Strategy '{self.strategy_name}' not found")
            return

        st.subheader(f"📊 Strategy Analysis: {self.strategy_name}")

        # Get data
        trades_df = self.strategy_data["data"]
        equity_curve = self.strategy_data["equity_curve"]

        # Calculate metrics
        summary_stats = DataHandler.get_strategy_summary(trades_df)
        advanced_metrics = StrategyCalculations.calculate_advanced_metrics(
            equity_curve, trades_df, self.initial_balance
        )

        # Combine all metrics
        all_metrics = {**summary_stats, **advanced_metrics}

        # Create tabs
        tab1, tab2, tab3, tab4 = st.tabs(
            [
                "📈 Summary & Charts",
                "💹 Equity Curve",
                "📊 Detailed Statistics",
                "📋 Trade Details",
            ]
        )

        with tab1:
            self._render_summary_tab(all_metrics, trades_df, equity_curve)

        with tab2:
            self._render_equity_tab(equity_curve)

        with tab3:
            self._render_statistics_tab(advanced_metrics, equity_curve, trades_df)

        with tab4:
            self._render_trades_tab(trades_df)

    def _render_summary_tab(self, metrics, trades_df, equity_curve):
        """Render summary and charts tab"""
        st.subheader("📊 Performance Summary")

        # Summary cards
        create_summary_cards(metrics)

        st.divider()

        # Charts in columns
        col1, col2 = st.columns(2)

        with col1:
            # Performance radar chart
            performance_chart = ChartGenerator.create_performance_summary_chart(metrics)
            st.plotly_chart(performance_chart, use_container_width=True)

            # P&L distribution
            pnl_chart = ChartGenerator.create_pnl_chart(trades_df, "P&L Distribution")
            st.plotly_chart(pnl_chart, use_container_width=True)

        with col2:
            # Combined equity and drawdown chart
            combined_chart = ChartGenerator.create_combined_equity_drawdown_chart(
                equity_curve, f"Equity and Drawdown - {self.strategy_name}"
            )
            st.plotly_chart(combined_chart, use_container_width=True)

            # Monthly returns heatmap
            monthly_returns = StrategyCalculations.calculate_monthly_returns(
                equity_curve
            )
            if not monthly_returns.empty:
                heatmap_chart = ChartGenerator.create_monthly_returns_heatmap(
                    monthly_returns, "Monthly Returns Heatmap"
                )
                st.plotly_chart(heatmap_chart, use_container_width=True)
            else:
                st.info("Not enough data for monthly returns heatmap")

    def _render_equity_tab(self, equity_curve):
        """Render equity curve tab"""
        st.subheader("💹 Equity Curve Analysis")

        if equity_curve.empty:
            st.warning("No equity data available (no closed trades)")
            return

        # Main equity curve
        equity_chart = ChartGenerator.create_equity_curve(
            equity_curve, f"Equity Curve - {self.strategy_name}"
        )
        st.plotly_chart(equity_chart, use_container_width=True)

        # Additional equity metrics
        col1, col2, col3 = st.columns(3)

        with col1:
            metric_card(
                "Starting Equity",
                f"${self.initial_balance:,.2f}",
            )

        with col2:
            final_equity = (
                equity_curve["equity"].iloc[-1]
                if not equity_curve.empty
                else self.initial_balance
            )
            metric_card(
                "Final Equity",
                f"${final_equity:,.2f}",
                delta=f"{final_equity - self.initial_balance:,.2f}$",
            )

        with col3:
            max_equity = (
                equity_curve["equity"].max()
                if not equity_curve.empty
                else self.initial_balance
            )
            metric_card(
                "Peak Equity",
                f"${max_equity:,.2f}",
            )

        # Equity statistics table
        if not equity_curve.empty:
            st.subheader("📈 Equity Statistics")

            equity_stats = {
                "Total Trades": len(equity_curve),
                "Average Trade P&L": equity_curve["trade_pnl"].mean(),
                "Best Trade": equity_curve["trade_pnl"].max(),
                "Worst Trade": equity_curve["trade_pnl"].min(),
                "Standard Deviation": equity_curve["trade_pnl"].std(),
                "Equity Volatility": equity_curve["equity"].pct_change().std() * 100,
            }

            stats_df = pd.DataFrame(
                [
                    {
                        "Metric": k,
                        "Value": (
                            int(v)
                            if "Trades" in k
                            else (
                                f"${v:,.2f}"
                                if "Trade" in k or "Deviation" in k
                                else f"{v:.2f}%" if "Volatility" in k else f"{v:,.0f}"
                            )
                        ),
                    }
                    for k, v in equity_stats.items()
                ]
            )

            st.dataframe(stats_df, use_container_width=True, hide_index=True)

    def _render_statistics_tab(self, metrics, equity_curve, trades_df):
        """Render detailed statistics tab"""
        st.subheader("📊 Detailed Performance Statistics")

        # Statistics table with chart buttons
        stats_table_with_charts(metrics, equity_curve, trades_df)

        # Additional analysis
        st.subheader("🔍 Advanced Analysis")

        col1, col2 = st.columns(2)

        with col1:
            st.write("**Trade Distribution**")
            closed_trades = trades_df[trades_df["is_closed"]]

            if not closed_trades.empty:
                trade_stats = {
                    "Winning Trades": len(closed_trades[closed_trades["net_pnl"] > 0]),
                    "Losing Trades": len(closed_trades[closed_trades["net_pnl"] < 0]),
                    "Breakeven Trades": len(
                        closed_trades[closed_trades["net_pnl"] == 0]
                    ),
                    "Average Win Size": closed_trades[closed_trades["net_pnl"] > 0][
                        "net_pnl"
                    ].mean(),
                    "Average Loss Size": closed_trades[closed_trades["net_pnl"] < 0][
                        "net_pnl"
                    ].mean(),
                    "Largest Win": closed_trades["net_pnl"].max(),
                    "Largest Loss": closed_trades["net_pnl"].min(),
                }

                for stat, value in trade_stats.items():
                    if pd.isna(value):
                        st.write(f"• {stat}: N/A")
                    elif "Trades" in stat:
                        st.write(f"• {stat}: {value:,.0f}")
                    else:
                        st.write(f"• {stat}: ${value:,.2f}")

            else:
                st.info("No closed trades available for distribution analysis")

        with col2:
            st.write("**Risk Metrics**")

            if not equity_curve.empty:
                returns = equity_curve["trade_pnl"].fillna(0)

                risk_metrics = {
                    "Value at Risk (95%)": returns.quantile(0.05),
                    "Expected Shortfall": returns[
                        returns <= returns.quantile(0.05)
                    ].mean(),
                    "Skewness": returns.skew(),
                    "Kurtosis": returns.kurtosis(),
                    "Best Month": returns.max(),
                    "Worst Month": returns.min(),
                }

                for metric, value in risk_metrics.items():
                    if pd.isna(value):
                        st.write(f"• {metric}: N/A")
                    elif "Month" in metric or "Risk" in metric or "Shortfall" in metric:
                        st.write(f"• {metric}: ${value:,.2f}")
                    else:
                        st.write(f"• {metric}: {value:.3f}")
            else:
                st.info("No equity data available for risk analysis")

    def _render_trades_tab(self, trades_df):
        """Render trade details tab"""
        st.subheader("📋 Trade Details")

        # Trade filters
        col1, col2, col3 = st.columns(3)

        with col1:
            trade_status = st.selectbox(
                "Filter by Status:",
                ["All", "Closed", "Open"],
                key=f"trade_status_{self.strategy_name}",
            )

        with col2:
            symbols = trades_df["symbol"].unique()
            selected_symbol = st.selectbox(
                "Filter by Symbol:",
                ["All"] + list(symbols),
                key=f"symbol_filter_{self.strategy_name}",
            )

        with col3:
            order_types = trades_df["order_type"].unique()
            selected_order_type = st.selectbox(
                "Filter by Order Type:",
                ["All"] + list(order_types),
                key=f"order_type_{self.strategy_name}",
            )

        # Apply filters
        filtered_trades = trades_df.copy()

        if trade_status == "Closed":
            filtered_trades = filtered_trades[filtered_trades["is_closed"]]
        elif trade_status == "Open":
            filtered_trades = filtered_trades[~filtered_trades["is_closed"]]

        if selected_symbol != "All":
            filtered_trades = filtered_trades[
                filtered_trades["symbol"] == selected_symbol
            ]

        if selected_order_type != "All":
            filtered_trades = filtered_trades[
                filtered_trades["order_type"] == selected_order_type
            ]

        # Display trade count
        st.write(f"**Showing {len(filtered_trades)} of {len(trades_df)} trades**")

        # Format trades for display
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
                "net_pnl": st.column_config.NumberColumn("Net P&L", format="$%.2f"),
                "pnl_usd": st.column_config.NumberColumn("P&L USD", format="$%.2f"),
            },
        )

        # Download button for filtered trades
        csv = filtered_trades.to_csv(index=False)
        st.download_button(
            label="📥 Download Filtered Trades",
            data=csv,
            file_name=f"{self.strategy_name}_trades_filtered.csv",
            mime="text/csv",
        )
