import pandas as pd
import numpy as np
import streamlit as st


class StrategyCalculations:
    @staticmethod
    @st.cache_data
    def calculate_advanced_metrics(equity_curve, trades_df, initial_balance):
        """Calculate advanced trading metrics"""
        if equity_curve.empty or trades_df.empty:
            return {}

        closed_trades = trades_df[trades_df["is_closed"]].copy()

        # Basic metrics
        returns = equity_curve["trade_pnl"].fillna(0)
        cumulative_returns = equity_curve["cumulative_pnl"]

        # Drawdown calculation
        running_max = cumulative_returns.expanding().max()
        drawdown = cumulative_returns - running_max
        max_drawdown = drawdown.min()
        max_drawdown_pct = (
            (max_drawdown / (initial_balance + running_max.iloc[drawdown.idxmin()])) * 100
            if not drawdown.empty
            else 0
        )

        # Sharpe ratio (assuming daily returns)
        if len(returns) > 1:
            sharpe_ratio = (
                returns.mean() / returns.std() * np.sqrt(252)
                if returns.std() != 0
                else 0
            )
        else:
            sharpe_ratio = 0

        # Calmar ratio
        calmar_ratio = (
            (cumulative_returns.iloc[-1] / abs(max_drawdown))
            if max_drawdown != 0
            else 0
        )

        # Recovery factor
        recovery_factor = (
            cumulative_returns.iloc[-1] / abs(max_drawdown) if max_drawdown != 0 else 0
        )

        # Consecutive wins/losses
        trade_results = (closed_trades["net_pnl"] > 0).astype(int)
        consecutive_wins = StrategyCalculations._max_consecutive(trade_results, 1)
        consecutive_losses = StrategyCalculations._max_consecutive(trade_results, 0)

        # Average trade duration
        avg_duration = (
            closed_trades["duration"].mean() if not closed_trades.empty else 0
        )

        # Expectancy
        win_rate = (
            (closed_trades["net_pnl"] > 0).mean() if not closed_trades.empty else 0
        )
        avg_win = (
            closed_trades[closed_trades["net_pnl"] > 0]["net_pnl"].mean()
            if not closed_trades[closed_trades["net_pnl"] > 0].empty
            else 0
        )
        avg_loss = (
            closed_trades[closed_trades["net_pnl"] < 0]["net_pnl"].mean()
            if not closed_trades[closed_trades["net_pnl"] < 0].empty
            else 0
        )
        expectancy = (win_rate * avg_win) + ((1 - win_rate) * avg_loss)

        metrics = {
            "Total Return": (
                cumulative_returns.iloc[-1] if not cumulative_returns.empty else 0
            ),
            "Total Return %": (
                (cumulative_returns.iloc[-1] / initial_balance) * 100
                if not cumulative_returns.empty
                else 0
            ),
            "Max Drawdown": max_drawdown,
            "Max Drawdown %": max_drawdown_pct,
            "Sharpe Ratio": sharpe_ratio,
            "Calmar Ratio": calmar_ratio,
            "Recovery Factor": recovery_factor,
            "Profit Factor": StrategyCalculations._calculate_profit_factor(
                closed_trades
            ),
            "Win Rate %": win_rate * 100,
            "Average Win": avg_win,
            "Average Loss": avg_loss,
            "Expectancy": expectancy,
            "Max Consecutive Wins": consecutive_wins,
            "Max Consecutive Losses": consecutive_losses,
            "Average Trade Duration (hours)": avg_duration,
            "Total Trades": len(trades_df),
            "Winning Trades": len(closed_trades[closed_trades["net_pnl"] > 0]),
            "Losing Trades": len(closed_trades[closed_trades["net_pnl"] < 0]),
        }

        return metrics

    @staticmethod
    def _calculate_profit_factor(trades_df):
        """Calculate profit factor"""
        if trades_df.empty:
            return 0

        gross_profit = trades_df[trades_df["net_pnl"] > 0]["net_pnl"].sum()
        gross_loss = abs(trades_df[trades_df["net_pnl"] < 0]["net_pnl"].sum())

        return (
            gross_profit / gross_loss
            if gross_loss > 0
            else float("inf") if gross_profit > 0 else 0
        )

    @staticmethod
    def _max_consecutive(series, value):
        """Calculate maximum consecutive occurrences of a value"""
        if series.empty:
            return 0

        groups = (series != value).cumsum()
        consecutive = series[series == value].groupby(groups).size()
        return consecutive.max() if not consecutive.empty else 0

    @staticmethod
    @st.cache_data
    def calculate_monthly_returns(equity_curve):
        """Calculate monthly returns"""
        if equity_curve.empty:
            return pd.DataFrame()

        monthly_data = equity_curve.set_index("datetime").resample("M").last()
        monthly_returns = monthly_data["equity"].pct_change() * 100

        return monthly_returns.to_frame("Monthly Return %")


class PortfolioCalculations:
    @staticmethod
    @st.cache_data
    def combine_strategies(strategies_data, initial_balance, start_date=None):
        """Combine multiple strategies into a portfolio"""
        if not strategies_data:
            return pd.DataFrame(), {}

        # Combine all equity curves
        combined_equity = pd.DataFrame()
        strategy_equities = {}

        for strategy_name, strategy_data in strategies_data.items():
            equity_curve = strategy_data["equity_curve"].copy()

            if start_date:
                equity_curve = equity_curve[equity_curve["datetime"] >= start_date]

            if not equity_curve.empty:
                # Remove duplicates and sort by datetime
                equity_curve = equity_curve.drop_duplicates(
                    subset=["datetime"]
                ).sort_values("datetime")

                # Set datetime as index
                equity_curve = equity_curve.set_index("datetime")

                # Store the cumulative P&L for this strategy
                strategy_equities[strategy_name] = equity_curve["cumulative_pnl"]

        if not strategy_equities:
            return pd.DataFrame(), {}

        # Create combined dataframe with proper handling of different time indices
        # First, get all unique timestamps from all strategies
        all_timestamps = set()
        for equity_series in strategy_equities.values():
            all_timestamps.update(equity_series.index)

        # Sort timestamps
        all_timestamps = sorted(all_timestamps)

        # Create a master index
        master_index = pd.DatetimeIndex(all_timestamps)

        # Reindex all strategies to the master index and forward fill
        aligned_strategies = {}
        for strategy_name, equity_series in strategy_equities.items():
            # Reindex to master index
            aligned_series = equity_series.reindex(master_index)

            # Forward fill missing values, then fill remaining NaN with 0
            aligned_series = aligned_series.fillna(method="ffill").fillna(0)

            aligned_strategies[strategy_name] = aligned_series

        # Create combined dataframe
        combined_df = pd.DataFrame(aligned_strategies)

        # Calculate portfolio metrics
        combined_df["Portfolio_PnL"] = combined_df.sum(axis=1)
        combined_df["Portfolio_Equity"] = initial_balance + combined_df["Portfolio_PnL"]

        # Add datetime back as a column
        combined_df = combined_df.reset_index()
        combined_df.rename(columns={"index": "datetime"}, inplace=True)

        # Calculate portfolio metrics
        portfolio_returns = combined_df["Portfolio_PnL"].diff().fillna(0)

        portfolio_metrics = {
            "Total Return": (
                combined_df["Portfolio_PnL"].iloc[-1] if not combined_df.empty else 0
            ),
            "Total Return %": (
                (combined_df["Portfolio_PnL"].iloc[-1] / initial_balance) * 100
                if not combined_df.empty
                else 0
            ),
            "Sharpe Ratio": (
                portfolio_returns.mean() / portfolio_returns.std() * np.sqrt(252)
                if portfolio_returns.std() != 0
                else 0
            ),
            "Max Drawdown": PortfolioCalculations._calculate_max_drawdown(
                combined_df["Portfolio_Equity"]
            ),
            "Max Drawdown %": (
                PortfolioCalculations._calculate_max_drawdown(
                    combined_df["Portfolio_Equity"]
                )
                / initial_balance
            )
            * 100,
            "Number of Strategies": len(strategy_equities),
            "Starting Capital": initial_balance,
            "Final Capital": (
                combined_df["Portfolio_Equity"].iloc[-1] if not combined_df.empty else 0
            ),
        }

        return combined_df, portfolio_metrics

    @staticmethod
    @st.cache_data
    def _calculate_max_drawdown(equity_series):
        """Calculate maximum drawdown for equity series"""
        if equity_series.empty:
            return 0

        running_max = equity_series.expanding().max()
        drawdown = equity_series - running_max
        return drawdown.min()

    @staticmethod
    @st.cache_data
    def calculate_portfolio_metrics(portfolio_data, all_trades, initial_balance):
        """Calculate portfolio-level metrics correctly"""
        if portfolio_data.empty or all_trades.empty:
            return {
                "Total Return": 0,
                "Total Return %": 0,
                "Win Rate %": 0,
                "Profit Factor": 0,
                "Sharpe Ratio": 0,
                "Max Drawdown": 0,
                "Max Drawdown %": 0,
                "Total Trades": len(all_trades),
                "Closed Trades": 0,
                "Open Trades": len(all_trades),
            }

        closed_trades = all_trades[all_trades["is_closed"]]

        if closed_trades.empty:
            return {
                "Total Return": 0,
                "Total Return %": 0,
                "Win Rate %": 0,
                "Profit Factor": 0,
                "Sharpe Ratio": 0,
                "Max Drawdown": 0,
                "Max Drawdown %": 0,
                "Total Trades": len(all_trades),
                "Closed Trades": 0,
                "Open Trades": len(all_trades),
            }

        # Calculate metrics from trades
        winning_trades = closed_trades[closed_trades["net_pnl"] > 0]
        losing_trades = closed_trades[closed_trades["net_pnl"] < 0]

        total_wins = winning_trades["net_pnl"].sum() if len(winning_trades) > 0 else 0
        total_losses = (
            abs(losing_trades["net_pnl"].sum()) if len(losing_trades) > 0 else 0
        )

        total_return = closed_trades["net_pnl"].sum()
        win_rate = (
            (len(winning_trades) / len(closed_trades)) * 100
            if len(closed_trades) > 0
            else 0
        )
        profit_factor = (
            total_wins / total_losses
            if total_losses > 0
            else (float("inf") if total_wins > 0 else 0)
        )

        # Calculate drawdown from portfolio equity
        portfolio_equity = portfolio_data["Portfolio_Equity"]
        peak = portfolio_equity.expanding().max()
        drawdown = portfolio_equity - peak
        max_drawdown = drawdown.min()
        max_drawdown_pct = (
            (max_drawdown / peak[drawdown.idxmin()]) * 100
            if peak[drawdown.idxmin()] != 0
            else 0
        )

        # Calculate Sharpe Ratio
        portfolio_returns = portfolio_data["Portfolio_PnL"].diff().fillna(0)
        sharpe_ratio = (
            portfolio_returns.mean() / portfolio_returns.std() * np.sqrt(252)
            if portfolio_returns.std() != 0
            else 0
        )

        return {
            "Total Return": total_return,
            "Total Return %": (total_return / initial_balance) * 100,
            "Win Rate %": win_rate,
            "Profit Factor": (
                profit_factor if profit_factor != float("inf") else 999.99
            ),  # Cap for display
            "Sharpe Ratio": sharpe_ratio,  # Add Sharpe Ratio to returned dictionary
            "Max Drawdown": max_drawdown,
            "Max Drawdown %": max_drawdown_pct,
            "Total Trades": len(all_trades),
            "Closed Trades": len(closed_trades),
            "Open Trades": len(all_trades) - len(closed_trades),
            "Average Win": (
                winning_trades["net_pnl"].mean() if len(winning_trades) > 0 else 0
            ),
            "Average Loss": (
                losing_trades["net_pnl"].mean() if len(losing_trades) > 0 else 0
            ),
        }

    @staticmethod
    @st.cache_data
    def combine_all_trades(strategies_data, start_date=None):
        """Combine all trades from selected strategies"""
        all_trades = []

        for strategy_name, strategy_data in strategies_data.items():
            trades = strategy_data["data"].copy()
            trades["strategy"] = strategy_name

            if start_date:
                trades = trades[trades["entry_time"] >= start_date]

            all_trades.append(trades)

        if all_trades:
            return pd.concat(all_trades, ignore_index=True)
        else:
            return pd.DataFrame()
