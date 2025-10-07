import pandas as pd
import streamlit as st
from datetime import datetime


class DataHandler:
    def __init__(self, initial_balance):
        self.required_columns = [
            "ea_name",
            "magic_number",
            "ticket",
            "order_type",
            "symbol",
            "initial_volume",
            "closed_volume",
            "entry_time",
            "exit_time",
            "entry_price",
            "exit_price",
            "commission",
            "swap",
            "pnl_pips",
            "pnl_usd",
        ]
        self.initial_balance = initial_balance

    @st.cache_data
    def validate_csv(_self, df):
        """Validate CSV structure and required columns"""
        missing_columns = set(_self.required_columns) - set(df.columns)
        if missing_columns:
            return False, f"Missing columns: {', '.join(missing_columns)}"
        return True, "Valid CSV structure"

    @st.cache_data
    def process_strategy_data(_self, df, strategy_name):
        """Process and clean strategy data"""
        try:
            # Make a copy to avoid modifying original
            processed_df = df.copy()

            # Convert time columns
            processed_df["entry_time"] = pd.to_datetime(processed_df["entry_time"])
            processed_df["exit_time"] = pd.to_datetime(processed_df["exit_time"])

            # Replace invalid exit times (1970.01.01) with NaT for open positions
            processed_df.loc[processed_df["exit_time"].dt.year == 1970, "exit_time"] = (
                pd.NaT
            )

            # Convert numeric columns
            numeric_columns = [
                "initial_volume",
                "closed_volume",
                "entry_price",
                "exit_price",
                "commission",
                "swap",
                "pnl_pips",
                "pnl_usd",
            ]
            for col in numeric_columns:
                processed_df[col] = pd.to_numeric(processed_df[col], errors="coerce")

            # Add calculated columns
            processed_df["is_closed"] = ~processed_df["exit_time"].isna()
            processed_df["duration"] = (
                processed_df["exit_time"] - processed_df["entry_time"]
            ).dt.total_seconds() / 3600  # hours
            processed_df["net_pnl"] = (
                processed_df["pnl_usd"]
                + processed_df["commission"]
                + processed_df["swap"]
            )

            # Sort by entry time
            processed_df = processed_df.sort_values("entry_time")

            return processed_df, None

        except Exception as e:
            return None, f"Error processing data: {str(e)}"

    @st.cache_data
    def calculate_equity_curve(_self, df):
        """Calculate equity curve from trades"""
        closed_trades = df[df["is_closed"]].copy()
        if closed_trades.empty:
            return pd.DataFrame(columns=["datetime", "equity", "cumulative_pnl"])

        # Sort by exit time for closed trades
        closed_trades = closed_trades.sort_values("exit_time")
        closed_trades["cumulative_pnl"] = closed_trades["net_pnl"].cumsum()

        # Create equity curve dataframe
        equity_curve = pd.DataFrame(
            {
                "datetime": closed_trades["exit_time"],
                "equity": _self.initial_balance
                + closed_trades["cumulative_pnl"],  # Assuming starting balance of 10k
                "cumulative_pnl": closed_trades["cumulative_pnl"],
                "trade_pnl": closed_trades["net_pnl"],
            }
        )

        return equity_curve

    def load_strategy(self, uploaded_file, strategy_name):
        """Load and process a strategy CSV file"""
        try:
            df = pd.read_csv(uploaded_file)

            # Validate structure
            is_valid, message = self.validate_csv(df)
            if not is_valid:
                return None, message

            # Process data
            processed_df, error = self.process_strategy_data(df, strategy_name)
            if error:
                return None, error

            # Calculate equity curve
            equity_curve = self.calculate_equity_curve(processed_df)

            strategy_data = {
                "name": strategy_name,
                "data": processed_df,
                "equity_curve": equity_curve,
                "upload_time": datetime.now(),
            }

            return strategy_data, "Strategy loaded successfully"

        except Exception as e:
            return None, f"Error loading strategy: {str(e)}"

    @staticmethod
    @st.cache_data
    def get_strategy_summary(df):
        """Calculate basic strategy statistics"""
        closed_trades = df[df["is_closed"]]

        if closed_trades.empty:
            return {
                "total_trades": len(df),
                "closed_trades": 0,
                "open_trades": len(df),
                "total_pnl": 0,
                "win_rate": 0,
                "avg_win": 0,
                "avg_loss": 0,
                "profit_factor": 0,
                "max_drawdown": 0,
            }

        winning_trades = closed_trades[closed_trades["net_pnl"] > 0]
        losing_trades = closed_trades[closed_trades["net_pnl"] < 0]

        total_wins = winning_trades["net_pnl"].sum() if not winning_trades.empty else 0
        total_losses = (
            abs(losing_trades["net_pnl"].sum()) if not losing_trades.empty else 0
        )

        summary = {
            "total_trades": len(df),
            "closed_trades": len(closed_trades),
            "open_trades": len(df) - len(closed_trades),
            "total_pnl": closed_trades["net_pnl"].sum(),
            "win_rate": (
                len(winning_trades) / len(closed_trades) * 100
                if len(closed_trades) > 0
                else 0
            ),
            "avg_win": (
                winning_trades["net_pnl"].mean() if not winning_trades.empty else 0
            ),
            "avg_loss": (
                losing_trades["net_pnl"].mean() if not losing_trades.empty else 0
            ),
            "profit_factor": (
                total_wins / total_losses
                if total_losses > 0
                else float("inf") if total_wins > 0 else 0
            ),
            "max_drawdown": 0,  # Will be calculated separately
        }

        return summary
