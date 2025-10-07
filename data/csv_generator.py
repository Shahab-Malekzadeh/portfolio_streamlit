import csv
import os
import random
from datetime import datetime, timedelta


def calculate_pnl_usd(volume: float, movement_pips: float) -> float:
    pip_value = volume * 10  # $10 per pip per standard lot
    pnl_usd = movement_pips * pip_value
    return pnl_usd


def generate_random_orders_csv(
    ea_name, magic_number, symbol, num_rows, profit_weight=0
):
    """
    Generates a CSV file of random orders with specified parameters.

    Parameters:
      - ea_name: string, the EA name for each order.
      - magic_number: int, a constant magic number to use for each order.
      - symbol: string, the symbol to use in the CSV.
      - num_rows: int, the number of orders to generate.
      - profit_weight: float between -1 and 1, controls profit/loss distribution.
        - 1.0: Always profitable (but with random profit amounts)
        - 0.5: 75% profitable trades
        - 0.0: 50% profitable trades (neutral)
        - -0.5: 25% profitable trades (75% losing)
        - -1.0: Always losing (but with random loss amounts)
    """
    header = [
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

    # Clamp profit_weight to valid range
    profit_weight = max(-1.0, min(1.0, profit_weight))

    # Convert profit_weight to probability of profitable trade
    # profit_weight of 1 = 100% profitable, 0 = 50% profitable, -1 = 0% profitable
    profit_probability = (profit_weight + 1) / 2

    # Settings and base values
    base_ticket = random.randint(10_000, 99_999)  # starting ticket number
    order_types = ["Buy", "Sell"]
    # Start entry time for orders
    current_entry_time = datetime(2025, 1, 1, 22, 0, 0)
    # Price range for different symbols
    price_ranges = {
        "EURUSD": (1.02000, 1.04000),
        "GBPUSD": (1.24000, 1.28000),
        "AUDUSD": (0.65000, 0.68000),
    }
    price_low, price_high = price_ranges.get(symbol, (1.02000, 1.04000))

    # Create the csv_files folder if it doesn't exist
    os.makedirs("csv_files", exist_ok=True)

    # Update output_file path to include csv_files subfolder
    output_file = os.path.join("csv_files", f"{ea_name}.csv")
    with open(output_file, mode="w", newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(header)

        for i in range(num_rows):
            current_ticket = base_ticket + i
            order_type = random.choice(order_types)

            # Generate a random volume between 0.05 and 1.0, rounded to two decimals.
            volume = round(random.uniform(0.05, 1.0), 2)
            initial_volume = closed_volume = volume

            # Increase entry_time steadily: add between 5 minutes and 4 hours.
            time_increment = timedelta(minutes=random.randint(5, 240))
            current_entry_time += time_increment
            entry_time_str = current_entry_time.strftime("%Y.%m.%d %H:%M:%S")

            # Generate exit_time as a random time after entry_time (1 minute to 48 hours later).
            exit_increment = timedelta(minutes=random.randint(1, 2880))
            exit_time = current_entry_time + exit_increment
            exit_time_str = exit_time.strftime("%Y.%m.%d %H:%M:%S")

            # Generate entry price randomly.
            entry_price = round(random.uniform(price_low, price_high), 5)

            # Determine if this trade should be profitable based on profit_weight
            should_be_profitable = random.random() < profit_probability

            # Generate exit price based on whether trade should be profitable
            if should_be_profitable:
                # Generate a profitable trade
                if order_type == "Buy":
                    # For Buy orders, exit_price should be higher than entry_price
                    min_exit = entry_price + 0.00010  # At least 1 pip profit
                    max_exit = min(
                        price_high, entry_price + 0.00200
                    )  # Max 20 pips profit
                    exit_price = round(random.uniform(min_exit, max_exit), 5)
                else:  # Sell order
                    # For Sell orders, exit_price should be lower than entry_price
                    max_exit = entry_price - 0.00010  # At least 1 pip profit
                    min_exit = max(
                        price_low, entry_price - 0.00200
                    )  # Max 20 pips profit
                    exit_price = round(random.uniform(min_exit, max_exit), 5)
            else:
                # Generate a losing trade
                if order_type == "Buy":
                    # For Buy orders, exit_price should be lower than entry_price
                    max_exit = entry_price - 0.00010  # At least 1 pip loss
                    min_exit = max(price_low, entry_price - 0.00200)  # Max 20 pips loss
                    exit_price = round(random.uniform(min_exit, max_exit), 5)
                else:  # Sell order
                    # For Sell orders, exit_price should be higher than entry_price
                    min_exit = entry_price + 0.00010  # At least 1 pip loss
                    max_exit = min(
                        price_high, entry_price + 0.00200
                    )  # Max 20 pips loss
                    exit_price = round(random.uniform(min_exit, max_exit), 5)

            # Calculate PnL in pips based on the difference between entry and exit prices.
            # For Sell orders: Profit (pips) is positive if entry_price > exit_price.
            # For Buy orders: Profit (pips) is positive if exit_price > entry_price.
            if order_type == "Sell":
                pnl_pips = round((entry_price - exit_price) * 10000, 1)
            else:
                pnl_pips = round((exit_price - entry_price) * 10000, 1)

            # Calculate pnl_usd using volume.
            pnl_usd = calculate_pnl_usd(volume, pnl_pips)

            # Commission: each 1.0 lot results in a commission of $3.50.
            commission = round(-(initial_volume / 1.0) * 3.5, 2)

            # Swap: usually zero, with a 20% chance of a random nonzero swap between -5 and 5.
            swap = 0.0
            if random.random() < 0.2:
                swap = round(random.uniform(-5, 5), 3)

            row = [
                ea_name,
                magic_number,
                current_ticket,
                order_type,
                symbol,
                f"{initial_volume:.2f}",
                f"{closed_volume:.2f}",
                entry_time_str,
                exit_time_str,
                f"{entry_price:.5f}",
                f"{exit_price:.5f}",
                f"{commission:.2f}",
                f"{swap:.2f}",
                f"{pnl_pips:.1f}",
                f"{pnl_usd:.2f}",
            ]

            writer.writerow(row)


if __name__ == "__main__":
    strategy_list = [
        # {
        #     "ea_name": "profitable_strategy_1",
        #     "magic_number": 123456,
        #     "symbol": "EURUSD",
        #     "num_rows": 1000,
        #     "profit_weight": 0.8,  # 90% profitable trades
        # },
        # {
        #     "ea_name": "losing_strategy_1",
        #     "magic_number": 123457,
        #     "symbol": "GBPUSD",
        #     "num_rows": 1000,
        #     "profit_weight": -0.6,  # 20% profitable trades (80% losing)
        # },
        # {
        #     "ea_name": "neutral_strategy_1",
        #     "magic_number": 123458,
        #     "symbol": "AUDUSD",
        #     "num_rows": 1000,
        #     "profit_weight": 0.0,  # 50% profitable trades
        # },
        # {
        #     "ea_name": "always_profitable",
        #     "magic_number": 123459,
        #     "symbol": "EURUSD",
        #     "num_rows": 1000,
        #     "profit_weight": 1.0,  # 100% profitable trades
        # },
        # {
        #     "ea_name": "always_losing",
        #     "magic_number": 123460,
        #     "symbol": "GBPUSD",
        #     "num_rows": 1000,
        #     "profit_weight": -1.0,  # 0% profitable trades (100% losing)
        # },
        {
            "ea_name": "profitable_strategy_0_0_1_1",
            "magic_number": 123451,
            "symbol": "EURUSD",
            "num_rows": 1000,
            "profit_weight": 0.07,
        },
        {
            "ea_name": "profitable_strategy_0_0_1_2",
            "magic_number": 123452,
            "symbol": "EURUSD",
            "num_rows": 1000,
            "profit_weight": 0.07,
        },
        {
            "ea_name": "profitable_strategy_0_0_1_3",
            "magic_number": 123453,
            "symbol": "EURUSD",
            "num_rows": 1000,
            "profit_weight": 0.07,
        },
        {
            "ea_name": "profitable_strategy_0_0_1_4",
            "magic_number": 123454,
            "symbol": "EURUSD",
            "num_rows": 1000,
            "profit_weight": 0.07,
        },
        {
            "ea_name": "profitable_strategy_0_0_1_5",
            "magic_number": 123455,
            "symbol": "EURUSD",
            "num_rows": 1000,
            "profit_weight": 0.07,
        },
        {
            "ea_name": "profitable_strategy_0_0_1_6",
            "magic_number": 123456,
            "symbol": "EURUSD",
            "num_rows": 1000,
            "profit_weight": 0.07,
        },
        {
            "ea_name": "profitable_strategy_0_0_1_7",
            "magic_number": 123457,
            "symbol": "GBPUSD",
            "num_rows": 1000,
            "profit_weight": 0.07,
        },
        {
            "ea_name": "profitable_strategy_0_0_1_8",
            "magic_number": 123458,
            "symbol": "AUDUSD",
            "num_rows": 1000,
            "profit_weight": 0.07,
        },
        {
            "ea_name": "profitable_strategy_0_0_1_9",
            "magic_number": 123459,
            "symbol": "EURUSD",
            "num_rows": 1000,
            "profit_weight": 0.07,
        },
        {
            "ea_name": "profitable_strategy_0_0_1_10",
            "magic_number": 123460,
            "symbol": "GBPUSD",
            "num_rows": 1000,
            "profit_weight": 0.07,
        },
        # {
        #     "ea_name": "profitable_strategy_0_0_1_11",
        #     "magic_number": 123461,
        #     "symbol": "EURUSD",
        #     "num_rows": 1000,
        #     "profit_weight": 0.07,
        # },
        # {
        #     "ea_name": "profitable_strategy_0_0_1_12",
        #     "magic_number": 123462,
        #     "symbol": "EURUSD",
        #     "num_rows": 1000,
        #     "profit_weight": 0.07,
        # },
        # {
        #     "ea_name": "profitable_strategy_0_0_1_13",
        #     "magic_number": 123463,
        #     "symbol": "GBPUSD",
        #     "num_rows": 1000,
        #     "profit_weight": 0.07,
        # },
        # {
        #     "ea_name": "profitable_strategy_0_0_1_14",
        #     "magic_number": 123464,
        #     "symbol": "AUDUSD",
        #     "num_rows": 1000,
        #     "profit_weight": 0.07,
        # },
        # {
        #     "ea_name": "profitable_strategy_0_0_1_15",
        #     "magic_number": 123465,
        #     "symbol": "EURUSD",
        #     "num_rows": 1000,
        #     "profit_weight": 0.07,
        # },
        # {
        #     "ea_name": "profitable_strategy_0_0_1_16",
        #     "magic_number": 123466,
        #     "symbol": "GBPUSD",
        #     "num_rows": 1000,
        #     "profit_weight": 0.07,
        # },
        # {
        #     "ea_name": "profitable_strategy_0_0_1_17",
        #     "magic_number": 123467,
        #     "symbol": "GBPUSD",
        #     "num_rows": 1000,
        #     "profit_weight": 0.07,
        # },
        # {
        #     "ea_name": "profitable_strategy_0_0_1_18",
        #     "magic_number": 123468,
        #     "symbol": "AUDUSD",
        #     "num_rows": 1000,
        #     "profit_weight": 0.07,
        # },
        # {
        #     "ea_name": "profitable_strategy_0_0_1_19",
        #     "magic_number": 123469,
        #     "symbol": "EURUSD",
        #     "num_rows": 1000,
        #     "profit_weight": 0.07,
        # },
        # {
        #     "ea_name": "profitable_strategy_0_0_1_20",
        #     "magic_number": 123470,
        #     "symbol": "GBPUSD",
        #     "num_rows": 1000,
        #     "profit_weight": 0.07,
        # },
    ]

    for item in strategy_list:
        generate_random_orders_csv(
            ea_name=item["ea_name"],
            magic_number=item["magic_number"],
            symbol=item["symbol"],
            num_rows=item["num_rows"],
            profit_weight=item.get(
                "profit_weight", 0.0
            ),  # Default to neutral if not specified
        )
        print(
            f"CSV file generated as '{item['ea_name']}.csv' with profit_weight: {item.get('profit_weight', 0.0)}"
        )
