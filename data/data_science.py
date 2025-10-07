import pandas as pd

# 1. Load your CSV (adjust filename as needed)
df = pd.read_csv("csv_files/hedge_squeeze_trim_GBPCHF.csv")

# 2. Define the three columns you want to sum
cols = ["pnl_usd", "commission", "swap"]  # replace with your actual column names

# 3. Compute the row-wise sum of those three columns
df["row_sum"] = df[cols].sum(axis=1)

# 4. Compute the total sum across all rows
grand_total = df["row_sum"].sum()

print("Row-wise sums added as 'row_sum' column:")
print(df.head(), "\n")
print(f"Grand total of all row_sums: {grand_total}")
