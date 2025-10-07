import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd


class ChartGenerator:
    @staticmethod
    def create_equity_curve(equity_data, title="Equity Curve"):
        """Create equity curve chart"""
        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=equity_data["datetime"],
                y=equity_data["equity"],
                mode="lines",
                name="Equity",
                line=dict(color="#2E86AB", width=2),
                hovertemplate="<b>Date:</b> %{x}<br><b>Equity:</b> $%{y:,.2f}<extra></extra>",
            )
        )

        fig.update_layout(
            title=title,
            xaxis_title="Date",
            yaxis_title="Equity ($)",
            hovermode="x unified",
            template="plotly_white",
            height=500,
        )

        return fig

    @staticmethod
    def create_pnl_chart(trades_df, title="P&L Distribution"):
        """Create P&L distribution chart"""
        closed_trades = trades_df[trades_df["is_closed"]]

        if closed_trades.empty:
            fig = go.Figure()
            fig.add_annotation(
                text="No closed trades available",
                xref="paper",
                yref="paper",
                x=0.5,
                y=0.5,
                showarrow=False,
            )
            return fig

        fig = go.Figure()

        # Histogram of P&L
        fig.add_trace(
            go.Histogram(
                x=closed_trades["net_pnl"],
                nbinsx=30,
                name="P&L Distribution",
                marker_color="rgba(46, 134, 171, 0.7)",
                hovertemplate="<b>P&L Range:</b> %{x}<br><b>Count:</b> %{y}<extra></extra>",
            )
        )

        fig.update_layout(
            title=title,
            xaxis_title="P&L ($)",
            yaxis_title="Frequency",
            template="plotly_white",
            height=400,
        )

        return fig

    @staticmethod
    def create_drawdown_chart(equity_data, title="Drawdown Chart"):
        """Create drawdown chart"""
        if equity_data.empty:
            return go.Figure()

        # Calculate drawdown
        running_max = equity_data["equity"].expanding().max()
        drawdown = ((equity_data["equity"] - running_max) / running_max) * 100

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=equity_data["datetime"],
                y=drawdown,
                mode="lines",
                fill="tonexty",
                name="Drawdown",
                line=dict(color="red", width=1),
                fillcolor="rgba(255, 0, 0, 0.3)",
                hovertemplate="<b>Date:</b> %{x}<br><b>Drawdown:</b> %{y:.2f}%<extra></extra>",
            )
        )

        fig.update_layout(
            title=title,
            xaxis_title="Date",
            yaxis_title="Drawdown (%)",
            hovermode="x unified",
            template="plotly_white",
            height=400,
        )

        return fig

    @staticmethod
    def create_combined_equity_drawdown_chart(
        equity_data, title="Equity and Drawdown Chart"
    ):
        """Create combined equity and drawdown chart with dual y-axes"""
        if equity_data.empty:
            return go.Figure()

        # Calculate drawdown
        running_max = equity_data["equity"].expanding().max()
        drawdown = ((equity_data["equity"] - running_max) / running_max) * 100

        fig = go.Figure()

        # Equity trace (left y-axis)
        fig.add_trace(
            go.Scatter(
                x=equity_data["datetime"],
                y=equity_data["equity"],
                mode="lines",
                name="Equity",
                line=dict(color="#2E86AB", width=2),
                hovertemplate="<b>Date:</b> %{x}<br><b>Equity:</b> $%{y:,.2f}<extra></extra>",
                yaxis="y1",
            )
        )

        # Drawdown trace (right y-axis)
        fig.add_trace(
            go.Scatter(
                x=equity_data["datetime"],
                y=drawdown,
                mode="lines",
                fill="tonexty",
                name="Drawdown",
                line=dict(color="red", width=1),
                fillcolor="rgba(255, 0, 0, 0.3)",
                hovertemplate="<b>Date:</b> %{x}<br><b>Drawdown:</b> %{y:.2f}%<extra></extra>",
                yaxis="y2",
            )
        )

        fig.update_layout(
            title=title,
            xaxis_title="Date",
            yaxis=dict(
                title="Equity ($)",
                titlefont=dict(color="#2E86AB"),
                tickfont=dict(color="#2E86AB"),
                side="left",
            ),
            yaxis2=dict(
                title="Drawdown (%)",
                titlefont=dict(color="red"),
                tickfont=dict(color="red"),
                side="right",
                overlaying="y",
                range=[drawdown.min() * 1.1, 0],
                showgrid=False,
            ),
            hovermode="x unified",
            template="plotly_white",
            height=500,
            legend=dict(yanchor="top", y=1.1, xanchor="left", x=0.01),
        )

        return fig

    @staticmethod
    def create_monthly_returns_heatmap(
        monthly_returns, title="Monthly Returns Heatmap"
    ):
        """Create monthly returns heatmap"""
        if monthly_returns.empty:
            return go.Figure()

        # Prepare data for heatmap
        monthly_data = monthly_returns.copy()
        monthly_data.index = pd.to_datetime(monthly_data.index)
        monthly_data["Year"] = monthly_data.index.year
        monthly_data["Month"] = monthly_data.index.month

        # Create pivot table
        heatmap_data = monthly_data.pivot_table(
            values="Monthly Return %", index="Year", columns="Month", fill_value=0
        )

        # Month names
        month_names = [
            "Jan",
            "Feb",
            "Mar",
            "Apr",
            "May",
            "Jun",
            "Jul",
            "Aug",
            "Sep",
            "Oct",
            "Nov",
            "Dec",
        ]

        fig = go.Figure(
            data=go.Heatmap(
                z=heatmap_data.values,
                x=[month_names[i - 1] for i in heatmap_data.columns],
                y=heatmap_data.index,
                colorscale="RdYlGn",
                hovertemplate="<b>%{y} %{x}:</b> %{z:.2f}%<extra></extra>",
                zmid=0,
            )
        )

        fig.update_layout(
            title=title,
            xaxis_title="Month",
            yaxis_title="Year",
            template="plotly_white",
            height=400,
        )

        return fig

    @staticmethod
    def create_performance_summary_chart(summary_stats):
        """Create four 1D gauge charts for performance metrics in a single 2x2 grid figure"""
        # Define metrics with default min and max values
        metrics = [
            {
                "name": "Win Rate %",
                "key": "Win Rate %",
                "default_min": 0,
                "default_max": 100,
                "color": "#2E86AB",
            },
            {
                "name": "Profit Factor",
                "key": "Profit Factor",
                "default_min": 0,
                "default_max": 5,
                "color": "#A23B72",
            },
            {
                "name": "Sharpe Ratio",
                "key": "Sharpe Ratio",
                "default_min": -5,
                "default_max": 10,
                "color": "#F18F01",
            },
            {
                "name": "Recovery Factor",
                "key": "Recovery Factor",
                "default_min": -1,
                "default_max": 10,
                "color": "#C73E1D",
            },
        ]

        # Create a 2x2 subplot grid
        fig = make_subplots(
            rows=2,
            cols=2,
            subplot_titles=[f"{m['name']}" for m in metrics],
            specs=[
                [{"type": "indicator"}, {"type": "indicator"}],
                [{"type": "indicator"}, {"type": "indicator"}],
            ],
        )

        # Process each metric
        for idx, metric in enumerate(metrics):
            # Get the value from summary_stats or default to default_min
            raw_value = summary_stats.get(metric["key"], metric["default_min"])
            display_value = round(raw_value, 2)

            # Initialize min and max values with defaults
            min_value = metric["default_min"]
            max_value = metric["default_max"]

            # Adjust range based on the single display_value
            if display_value < min_value:
                min_value = display_value
            if display_value > max_value:
                max_value = display_value

            # If summary_stats contains a list of values, calculate min/max from the list
            if isinstance(summary_stats.get(metric["key"], None), (list, tuple)):
                values = summary_stats[metric["key"]]
                calculated_min = min(values)
                calculated_max = max(values)
                # Further adjust min_value and max_value if list extremes exceed current range
                if calculated_min < min_value:
                    min_value = calculated_min
                if calculated_max > max_value:
                    max_value = calculated_max

            # Corrected tick values
            tickvals = [
                round(min_value, 2),
                round(min_value + 0.25 * (max_value - min_value), 2),
                round((min_value + max_value) / 2, 2),
                round(min_value + 0.75 * (max_value - min_value), 2),
                round(max_value, 2),
            ]
            ticktext = [val for val in tickvals]

            # Determine subplot position
            row = (idx // 2) + 1
            col = (idx % 2) + 1

            # Add gauge chart
            fig.add_trace(
                go.Indicator(
                    mode="gauge+number",
                    value=display_value,
                    number={
                        "font": {"size": 20, "color": "white"},
                        "valueformat": ".2f",
                    },
                    gauge={
                        "axis": {
                            "range": [min_value, max_value],
                            "tickwidth": 1,
                            "tickcolor": "gray",
                            "tickfont": {"color": "white"},
                            "tickvals": tickvals,
                            "ticktext": ticktext,
                        },
                        "bar": {"color": metric["color"]},
                        "borderwidth": 2,
                        "bordercolor": "gray",
                        "threshold": {
                            "line": {"color": "white", "width": 4},
                            "thickness": 0.75,
                            "value": display_value,
                        },
                    },
                ),
                row=row,
                col=col,
            )

        # Update layout for the entire figure
        fig.update_layout(
            title="Performance Summary",
            height=600,
            margin={"t": 100, "b": 0, "l": 50, "r": 50},
            font={"color": "white"},
            grid={"rows": 2, "columns": 2, "pattern": "independent"},
        )

        # Update subplot titles font and position
        for i, annotation in enumerate(fig["layout"]["annotations"]):
            annotation["font"] = dict(size=16, color="white")
            annotation["y"] = annotation["y"] + 0.01  # Move titles up for more space

        return fig

    @staticmethod
    def create_portfolio_equity_chart(
        portfolio_data, initial_balance, title="Portfolio Equity Curves"
    ):
        """Create portfolio equity chart with individual strategies"""
        fig = go.Figure()

        # Add individual strategy curves
        for col in portfolio_data.columns:
            if col not in ["Portfolio_PnL", "Portfolio_Equity", "datetime"]:
                fig.add_trace(
                    go.Scatter(
                        x=portfolio_data["datetime"],
                        y=initial_balance + portfolio_data[col],
                        mode="lines",
                        name=col,
                        opacity=0.7,
                        line=dict(width=1),
                        hovertemplate=f"<b>{col}:</b> %{{y:,.2f}}<extra></extra>",
                    )
                )

        # Add portfolio curve (emphasized)
        if "Portfolio_Equity" in portfolio_data.columns:
            fig.add_trace(
                go.Scatter(
                    x=portfolio_data["datetime"],
                    y=portfolio_data["Portfolio_Equity"],
                    mode="lines",
                    name="Portfolio",
                    line=dict(color="white", width=3),
                    hovertemplate="<b>Portfolio:</b> %{y:,.2f}<extra></extra>",
                )
            )

        fig.update_layout(
            title=title,
            xaxis_title="Date",
            yaxis_title="Equity ($)",
            hovermode="x unified",
            template="plotly_white",
            height=600,
            legend=dict(
                orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1
            ),
        )

        return fig

    @staticmethod
    def create_metric_timeline_chart(data, metric_name, title=None):
        """Create a timeline chart for a specific metric"""
        if title is None:
            title = f"{metric_name} Over Time"

        fig = go.Figure()

        fig.add_trace(
            go.Scatter(
                x=data.index if hasattr(data, "index") else range(len(data)),
                y=data.values if hasattr(data, "values") else data,
                mode="lines+markers",
                name=metric_name,
                line=dict(color="#2E86AB", width=2),
                marker=dict(size=4),
                hovertemplate=f"<b>{metric_name}:</b> %{{y:.2f}}<extra></extra>",
            )
        )

        fig.update_layout(
            title=title,
            xaxis_title="Time",
            yaxis_title=metric_name,
            template="plotly_white",
            height=400,
        )

        return fig
