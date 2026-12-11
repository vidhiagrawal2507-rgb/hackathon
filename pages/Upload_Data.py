import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans

st.set_page_config(page_title="Upload Data", layout="wide")
import theme
theme.apply()
st.title("Upload New Data")
st.write("Nayi sales file upload karo. Cleaning, RFM aur segments "
         "apne aap ban jayenge.")
st.caption("File me ye columns chahiye: Invoice, StockCode, Description, "
           "Quantity, InvoiceDate, Price, Customer ID, Country")

ACTIONS = {
    "Champions": "Reward them: festive gift hampers, loyalty points, early access to Diwali sale",
    "Promising": "Nurture them: WhatsApp offers to bring them back for a 2nd and 3rd purchase",
    "At Risk": "Win them back: personalised festive discount coupon on WhatsApp or SMS",
    "Lost": "Low-cost reactivation only: a cheap SMS or WhatsApp broadcast with a festive offer",
}
NEED = ["Invoice", "StockCode", "Description", "Quantity",
        "InvoiceDate", "Price", "CustomerID", "Country"]


@st.cache_data
def process(raw):
    df = raw.rename(columns={"Customer ID": "CustomerID",
                             "Invoice No": "Invoice"})
    df = df[NEED].copy()
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["Price"] = pd.to_numeric(df["Price"], errors="coerce")
    df = df.dropna(subset=["InvoiceDate", "Quantity", "Price"])
    df["Invoice"] = df["Invoice"].astype(str)
    df["IsReturn"] = df["Invoice"].str.startswith("C")
    df = df.drop_duplicates()
    df = df[df["Price"] > 0]
    df["Revenue"] = df["Quantity"] * df["Price"]

    sales = df[(~df["IsReturn"]) & (df["Quantity"] > 0)
               & (df["CustomerID"].notna())]
    if sales["CustomerID"].nunique() < 20:
        return df, None

    today = sales["InvoiceDate"].max() + pd.Timedelta(days=1)
    rfm = sales.groupby("CustomerID").agg(
        Recency=("InvoiceDate", lambda x: (today - x.max()).days),
        Frequency=("Invoice", "nunique"),
        Monetary=("Revenue", "sum"),
    ).reset_index()

    X = np.log1p(rfm[["Recency", "Frequency", "Monetary"]])
    X = StandardScaler().fit_transform(X)
    km = KMeans(n_clusters=4, random_state=42, n_init=10)
    rfm["Cluster"] = km.fit_predict(X)

    # groups ko apne aap naam do
    means = rfm.groupby("Cluster")[["Recency", "Monetary"]].mean()
    by_rec = means.sort_values("Recency")
    recent = by_rec.index[:2]
    old = by_rec.index[2:]
    names = {}
    r = means.loc[recent, "Monetary"].sort_values(ascending=False).index
    names[r[0]] = "Champions"
    names[r[1]] = "Promising"
    o = means.loc[old].sort_values("Recency").index
    names[o[0]] = "At Risk"
    names[o[1]] = "Lost"

    rfm["Segment"] = rfm["Cluster"].map(names)
    rfm["Action"] = rfm["Segment"].map(ACTIONS)
    return df, rfm


file = st.file_uploader("CSV ya Excel file chuno", type=["csv", "xlsx"])
if file is None:
    st.info("Abhi koi file upload nahi hui.")
    st.stop()

if file.name.lower().endswith(".csv"):
    raw = pd.read_csv(file)
else:
    raw = pd.read_excel(file)

cols = raw.rename(columns={"Customer ID": "CustomerID",
                           "Invoice No": "Invoice"}).columns
missing = [c for c in NEED if c not in cols]
if missing:
    st.error("Ye columns file me nahi mile: " + ", ".join(missing))
    st.stop()

with st.spinner("Cleaning + RFM chal raha hai..."):
    df, rfm = process(raw)

if rfm is None:
    st.error("Segments banane ke liye kam se kam 20 customers chahiye.")
    st.stop()

st.success("Pipeline poora hua.")

sales = df[(~df["IsReturn"]) & (df["Quantity"] > 0)]
k1, k2, k3, k4 = st.columns(4)
k1.metric("Rows (raw)", f"{len(raw):,}")
k2.metric("Rows (clean)", f"{len(df):,}")
k3.metric("Customers", f"{len(rfm):,}")
k4.metric("Revenue", f"₹{sales['Revenue'].sum():,.0f}")

st.subheader("Monthly Revenue")
m = sales.set_index("InvoiceDate")["Revenue"].resample("MS").sum()
m = m.reset_index()
st.plotly_chart(px.line(m, x="InvoiceDate", y="Revenue", markers=True),
                use_container_width=True)

st.subheader("Customer Segments")
left, right = st.columns(2)
cnt = rfm["Segment"].value_counts().reset_index()
cnt.columns = ["Segment", "Customers"]
left.plotly_chart(px.bar(cnt, x="Segment", y="Customers", color="Segment"),
                  use_container_width=True)
rev = rfm.groupby("Segment")["Monetary"].sum().reset_index()
right.plotly_chart(px.pie(rev, names="Segment", values="Monetary"),
                   use_container_width=True)

summary = rfm.groupby("Segment").agg(
    Customers=("CustomerID", "count"),
    Recency=("Recency", "mean"),
    Frequency=("Frequency", "mean"),
    Monetary=("Monetary", "mean"),
).round(1).reset_index()
summary["Action"] = summary["Segment"].map(ACTIONS)
st.dataframe(summary, use_container_width=True, hide_index=True)

st.download_button("Download segments (CSV)",
                   rfm.to_csv(index=False).encode("utf-8"),
                   file_name="rfm_segments.csv", mime="text/csv")