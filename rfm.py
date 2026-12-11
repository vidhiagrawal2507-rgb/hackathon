import pandas as pd
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

df = pd.read_parquet("clean.parquet")

# sirf asli kharidari: returns nahi, quantity positive, aur customer ID maujood
sales = df[(~df["IsReturn"]) & (df["Quantity"] > 0) & (df["CustomerID"].notna())]

# "aaj" = data ki aakhri date + 1 din
today = sales["InvoiceDate"].max() + pd.Timedelta(days=1)

# har customer ke liye R, F, M
rfm = sales.groupby("CustomerID").agg(
    Recency=("InvoiceDate", lambda x: (today - x.max()).days),
    Frequency=("Invoice", "nunique"),
    Monetary=("Revenue", "sum"),
).reset_index()

# numbers ko barabar scale pe laao (log + scale), phir 4 groups banao
X = np.log1p(rfm[["Recency", "Frequency", "Monetary"]])
X = StandardScaler().fit_transform(X)
rfm["Cluster"] = KMeans(n_clusters=4, random_state=42, n_init=10).fit_predict(X)

# har group ka average dikhao
summary = rfm.groupby("Cluster").agg(
    Customers=("CustomerID", "count"),
    Recency=("Recency", "mean"),
    Frequency=("Frequency", "mean"),
    Monetary=("Monetary", "mean"),
).round(1)
print(summary)

rfm.to_parquet("rfm.parquet")
print("Done! rfm.parquet ban gayi.")