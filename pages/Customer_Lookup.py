import pandas as pd
import streamlit as st

GBP_TO_INR = 120   # dashboard wala same rate

st.set_page_config(page_title="Customer Lookup", layout="wide")
st.title("Customer Lookup")
st.caption("Ek CustomerID daalo aur us customer ki poori profile dekho.")


def inr(x):
    x = float(x)
    if abs(x) >= 1e7:
        return f"₹{x / 1e7:,.2f} Cr"
    if abs(x) >= 1e5:
        return f"₹{x / 1e5:,.2f} L"
    return f"₹{x:,.0f}"


@st.cache_data
def load():
    rfm = pd.read_parquet("rfm.parquet")
    churn = pd.read_parquet("churn.parquet")
    d = rfm.merge(churn, on="CustomerID", how="left")
    d["CustomerID"] = d["CustomerID"].astype(int)
    d["Spend"] = d["Monetary"] * GBP_TO_INR
    return d


try:
    d = load()
except Exception as e:
    st.error("rfm.parquet ya churn.parquet nahi mili. Pehle rfm.py, "
             "name_segments.py aur churn.py chalao.")
    st.exception(e)
    st.stop()

with st.expander("Try these IDs (har segment ke top spenders)"):
    ex = d.sort_values("Spend", ascending=False).groupby("Segment").head(3)
    st.dataframe(
        ex[["CustomerID", "Segment", "Spend"]].sort_values("Segment"),
        hide_index=True,
        column_config={"Spend": st.column_config.NumberColumn(format="₹%d")},
    )

risky = d[d["Segment"] == "At Risk"]
default = int((risky if len(risky) else d).nlargest(1, "Spend")["CustomerID"].iloc[0])
cid = int(st.number_input("Customer ID", min_value=0, value=default, step=1))

row = d[d["CustomerID"] == cid]
if row.empty:
    st.warning("Ye Customer ID data me nahi mila. Upar 'Try these IDs' se koi ID lo.")
    st.stop()
r = row.iloc[0]

risk = 0.0 if pd.isna(r["ChurnRisk"]) else float(r["ChurnRisk"])
level = "Low" if risk < 0.4 else "Medium" if risk < 0.7 else "High"

st.subheader(f"Customer {cid}: {r['Segment']}")
c1, c2, c3, c4 = st.columns(4)
c1.metric("Last purchase", f"{int(r['Recency'])} days ago")
c2.metric("Orders", f"{int(r['Frequency'])}")
c3.metric("Total spend", inr(r["Spend"]))
c4.metric("Churn risk", f"{risk:.0%}", level, delta_color="off")
st.progress(min(max(risk, 0.0), 1.0))

pct = (d["Spend"] < r["Spend"]).mean()
st.write(f"Ye customer {pct:.0%} customers se zyada kharch karta hai.")
st.info("Recommended action: " + str(r["Action"]))

st.markdown("**Recent purchases**")
try:
    h = pd.read_parquet(
        "clean.parquet",
        columns=["CustomerID", "InvoiceDate", "Description", "Quantity",
                 "Revenue", "IsReturn"],
        filters=[("CustomerID", "==", float(cid))],
    )
    h = h[(~h["IsReturn"]) & (h["Quantity"] > 0)]
    h = h.sort_values("InvoiceDate", ascending=False).head(8)
    h["Amount"] = h["Revenue"] * GBP_TO_INR
    st.dataframe(
        h[["InvoiceDate", "Description", "Quantity", "Amount"]],
        hide_index=True,
        column_config={"Amount": st.column_config.NumberColumn(format="₹%d")},
    )
except Exception:
    st.caption("Purchase history is customer ke liye nahi dikh paayi.")
