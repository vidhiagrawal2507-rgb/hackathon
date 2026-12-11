import pandas as pd

print("Excel file padh rahe hain... (3-5 minute lag sakte hain, ruko)")
sheets = pd.read_excel("online_retail_II.xlsx", sheet_name=None)
df = pd.concat(sheets.values(), ignore_index=True)
print("Original rows:", len(df))

# column ka naam simple karo
df = df.rename(columns={"Customer ID": "CustomerID"})

# text columns ko text hi rakho
df["Invoice"] = df["Invoice"].astype(str)
df["StockCode"] = df["StockCode"].astype(str)

# C se shuru hone wale invoice = returns/cancellations
df["IsReturn"] = df["Invoice"].str.startswith("C")

# repeat rows hatao
df = df.drop_duplicates()

# zero ya galat price hatao
df = df[df["Price"] > 0]

# kamai nikalo
df["Revenue"] = df["Quantity"] * df["Price"]

# fast format me save karo
df.to_parquet("clean.parquet")

print("Clean rows:", len(df))
print("Done! clean.parquet ban gayi.")