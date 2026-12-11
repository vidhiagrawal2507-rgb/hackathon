import streamlit as st
import pandas as pd
import plotly.express as px
def inr(x):
    x = float(x)
    if abs(x) >= 1e7:
        return f"₹{x / 1e7:,.2f} Cr"
    if abs(x) >= 1e5:
        return f"₹{x / 1e5:,.2f} L"
    return f"₹{x:,.0f}"

st.set_page_config(page_title="Retail Intelligence", layout="wide")
import theme
theme.apply()
st.title("Online Retail Intelligence")

st.sidebar.page_link("pages/1_Gallery (8).py", label="Gallery")
st.sidebar.page_link("app.py", label="Dashboard")
st.sidebar.page_link("pages/Upload_Data.py", label="Upload Data")
st.sidebar.page_link("pages/3_Recommendations (6).py", label="Recommendations")
st.sidebar.divider()
st.sidebar.header("Currency")
rate = st.sidebar.number_input(
    "GBP to INR rate (Google pe check karo)",
    value=120.0, min_value=1.0, step=0.5,
)


@st.cache_data
def load_data(rate):
    df = pd.read_parquet("clean.parquet")
    rfm = pd.read_parquet("rfm.parquet")
    df["Revenue"] = df["Revenue"] * rate
    rfm["Monetary"] = rfm["Monetary"] * rate
    return df, rfm


df, rfm = load_data(rate)
# sirf asli bikri (returns hata ke)
sales_all = df[(~df["IsReturn"]) & (df["Quantity"] > 0)]

# ---- Sidebar filters ----
st.sidebar.header("Filters")

min_d = sales_all["InvoiceDate"].min().date()
max_d = sales_all["InvoiceDate"].max().date()
date_range = st.sidebar.date_input(
    "Date range", value=(min_d, max_d), min_value=min_d, max_value=max_d
)

countries = sorted(sales_all["Country"].unique())
chosen = st.sidebar.multiselect(
    "Country", countries, placeholder="All countries"
)

if len(date_range) == 2:
    start, end = date_range
else:
    start, end = min_d, max_d

sales = sales_all[
    (sales_all["InvoiceDate"].dt.date >= start)
    & (sales_all["InvoiceDate"].dt.date <= end)
]
if chosen:
    sales = sales[sales["Country"].isin(chosen)]

if sales.empty:
    st.warning("Is filter me koi data nahi mila. Filter badal ke dekho.")
    st.stop()

# ---- KPI cards ----
c1, c2, c3 = st.columns(3)
c1.metric("Total Revenue", inr(sales["Revenue"].sum()))
c2.metric("Customers", f"{sales['CustomerID'].nunique():,}")
c3.metric("Orders", f"{sales['Invoice'].nunique():,}")

# ---- Monthly revenue ----
st.subheader("Monthly Revenue")
monthly = sales.set_index("InvoiceDate")["Revenue"].resample("MS").sum()
monthly = monthly.reset_index()
fig1 = px.line(monthly, x="InvoiceDate", y="Revenue", markers=True)
festivals = [
    ("Holi", "2010-03-01"),
    ("Diwali", "2010-11-05"),
    ("Holi", "2011-03-20"),
    ("Diwali", "2011-10-26"),
]
for fname, fday in festivals:
    d = pd.Timestamp(fday)
    if pd.Timestamp(start) <= d <= pd.Timestamp(end):
        fig1.add_shape(type="line", x0=d, x1=d, y0=0, y1=1,
                       yref="paper",
                       line=dict(color="orange", dash="dash"))
        fig1.add_annotation(x=d, y=1, yref="paper", text=fname,
                            showarrow=False, yshift=10,
                            font=dict(color="orange"))
st.plotly_chart(fig1, use_container_width=True)
st.caption("Insight: Revenue ke sabse bade peak November 2010 aur November 2011 me aate hain, jab festive aur Christmas ki khareedari ka season hota hai. Iske baad revenue gir jaata hai. Aakhri mahina (Dec 2011) adhoora hai kyunki data 9 December tak hi hai.")
# ---- Top products and countries ----
st.subheader("Top Products and Countries")
p_col, c_col = st.columns(2)

skip_words = ["POSTAGE", "MANUAL", "BANK CHARGES", "AMAZON FEE",
              "ADJUST", "DISCOUNT", "CARRIAGE"]
desc = sales["Description"].fillna("").str.upper()
real = sales[~desc.str.contains("|".join(skip_words))]
top_p = real.groupby("Description")["Revenue"].sum().nlargest(10)
top_p = top_p.reset_index()
fig_p = px.bar(top_p, x="Revenue", y="Description", orientation="h",
               title="Top 10 products by revenue")
fig_p.update_layout(yaxis={"categoryorder": "total ascending"})
p_col.plotly_chart(fig_p, use_container_width=True)
p_col.caption("Insight: Sabse zyada revenue REGENCY CAKESTAND 3 TIER, WHITE HANGING HEART T-LIGHT HOLDER aur PARTY BUNTING jaise home decor aur gifting products se aata hai. Festive season se pehle inka stock bharke rakho aur inhe hamper aur offer me promote karo.")

top_c = sales.groupby("Country")["Revenue"].sum().nlargest(10)
top_c = top_c.reset_index()
fig_c = px.bar(top_c, x="Country", y="Revenue",
               title="Top 10 countries by revenue")
c_col.plotly_chart(fig_c, use_container_width=True)
c_col.caption("Insight: Revenue ka bada hissa United Kingdom se aata hai. Uske baad EIRE, Netherlands, Germany aur France hain, par ye UK ke saamne bahut chhote hain. Matlab dukaan apne ek hi bazaar pe bahut nirbhar hai, aur doosre desh me badhne ki gunjaish hai.")

# ---- Customer segments ----
st.subheader("Customer Segments")
st.caption("Segments poore data pe bane hain, sidebar filters inpe asar nahi karte.")
left, right = st.columns(2)

seg_count = rfm["Segment"].value_counts().reset_index()
seg_count.columns = ["Segment", "Customers"]
fig2 = px.bar(seg_count, x="Segment", y="Customers", color="Segment")
left.plotly_chart(fig2, use_container_width=True)

seg_rev = rfm.groupby("Segment")["Monetary"].sum().reset_index()
fig3 = px.pie(seg_rev, names="Segment", values="Monetary")
right.plotly_chart(fig3, use_container_width=True)
st.caption("Insight: Sirf lagbhag 20% customers (Champions) dukaan ke lagbhag 74% revenue ke zimmedar hain. Inhe festive gift hamper aur loyalty points se sambhal ke rakhna sabse zaroori hai. At Risk aur Lost customers ke liye WhatsApp ya SMS pe sasta win-back offer bhejo.")
# ---- Actions table ----
st.subheader("Recommended action for each segment")
actions = rfm[["Segment", "Action"]].drop_duplicates()
st.dataframe(actions, use_container_width=True)

# ---- Patterns: din aur ghante ka heatmap ----
st.subheader("When do customers buy? (day and hour)")
pat = sales.copy()
pat["Day"] = pat["InvoiceDate"].dt.day_name()
pat["Hour"] = pat["InvoiceDate"].dt.hour
heat = pat.groupby(["Day", "Hour"])["Invoice"].nunique()
heat = heat.reset_index(name="Orders")
heat = heat.pivot(index="Day", columns="Hour", values="Orders")
order = ["Monday", "Tuesday", "Wednesday", "Thursday",
         "Friday", "Saturday", "Sunday"]
heat = heat.reindex([d for d in order if d in heat.index])
fig_h = px.imshow(heat, aspect="auto", color_continuous_scale="Greens",
                  labels=dict(x="Hour of day", y="Day", color="Orders"))
st.plotly_chart(fig_h, use_container_width=True)
st.caption("Insight: Orders Tuesday se Thursday ko dopahar 12 se 1 baje ke aas-paas sabse zyada aate hain. Saturday ko dukaan lagbhag band rehti hai, aur Sunday ko sirf din ke kuch ghanton me orders aate hain.")

# ---- Returns analysis ----
st.subheader("Returns")
rets = df[df["IsReturn"]]
rets = rets[(rets["InvoiceDate"].dt.date >= start)
            & (rets["InvoiceDate"].dt.date <= end)]
if chosen:
    rets = rets[rets["Country"].isin(chosen)]

ret_value = -rets["Revenue"].sum()
sales_value = sales["Revenue"].sum()
rate = ret_value / sales_value if sales_value else 0

r1, r2 = st.columns(2)
r1.metric("Value of returns", inr(ret_value))
r2.metric("Returns as % of sales", f"{rate:.1%}")

top_r = rets.groupby("Description")["Revenue"].sum().nsmallest(10)
top_r = (-top_r).reset_index()
fig_r = px.bar(top_r, x="Revenue", y="Description", orientation="h",
               title="Top 10 returned products (by value)")
fig_r.update_layout(yaxis={"categoryorder": "total ascending"})
st.plotly_chart(fig_r, use_container_width=True)
st.caption("Insight: Poore data me kul sales ka lagbhag 7% maal wapas aata hai. Sabse zyada return hone wale products ki list upar hai, inki quality ya description check karne se returns kam ho sakte hain.")

# ---- Churn risk ----
st.subheader("Churn Risk")
st.caption("Model: Random Forest. Risk = agle 90 din me wapas na aane ki sambhavna.")
churn = pd.read_parquet("churn.parquet")
cr = rfm.merge(churn, on="CustomerID", how="inner")

high = cr[cr["ChurnRisk"] >= 0.7]
k1, k2, k3 = st.columns(3)
k1.metric("High-risk customers (70%+)", f"{len(high):,}")
k2.metric("Average churn risk", f"{cr['ChurnRisk'].mean():.0%}")
k3.metric("Spend of high-risk customers", inr(high["Monetary"].sum()))

a_col, b_col = st.columns(2)
fig_hist = px.histogram(cr, x="ChurnRisk", nbins=20,
                        title="Distribution of churn risk")
a_col.plotly_chart(fig_hist, use_container_width=True)

seg_risk = cr.groupby("Segment")["ChurnRisk"].mean().reset_index()
fig_sr = px.bar(seg_risk, x="Segment", y="ChurnRisk", color="Segment",
                title="Average churn risk by segment")
b_col.plotly_chart(fig_sr, use_container_width=True)
st.caption("Insight: Churn ka sabse bada signal Recency hai, yaani customer kitne din se nahi aaya. Jo customer kuch hafte se gayab ho, usse festive offer ya WhatsApp reminder bhejna sabse kaam ka hai. Model ki accuracy lagbhag 72% aur AUC 0.78 hai.")

st.markdown("**Valuable customers at risk (pehle inhe call/email karo)**")
at_risk = cr[cr["ChurnRisk"] >= 0.5].nlargest(15, "Monetary")
show = at_risk[["CustomerID", "Segment", "Recency", "Frequency",
                "Monetary", "ChurnRisk"]].copy()
show["CustomerID"] = show["CustomerID"].astype(int)
show["Monetary"] = show["Monetary"].round(0)
show["ChurnRisk"] = (show["ChurnRisk"] * 100).round(0)
st.dataframe(show, use_container_width=True)

# ---- Product recommender ----
st.subheader("Customers Also Bought")
st.caption("Item-based recommender: jin products ko same customers "
           "kharidte hain, wo similar maane jaate hain.")


@st.cache_data
def build_recommender():
    from sklearn.metrics.pairwise import cosine_similarity

    d = df[(~df["IsReturn"]) & (df["Quantity"] > 0)]
    d = d[d["CustomerID"].notna() & d["Description"].notna()]
    # sirf asli products (POST, BANK CHARGES jaise codes hatao)
    d = d[d["StockCode"].str[0].str.isdigit()]

    names = d.groupby("StockCode")["Description"].agg(lambda x: x.mode().iloc[0])

    buyers = d.groupby("StockCode")["CustomerID"].nunique()
    top = buyers.nlargest(1500).index
    pairs = d[d["StockCode"].isin(top)][["CustomerID", "StockCode"]]
    pairs = pairs.drop_duplicates()

    mat = pd.crosstab(pairs["CustomerID"], pairs["StockCode"])
    sim = cosine_similarity(mat.T.values)
    sim = pd.DataFrame(sim, index=mat.columns, columns=mat.columns)
    return sim, names


with st.spinner("Recommender bana rahe hain (pehli baar 30-60 second lagte hain)..."):
    sim, names = build_recommender()

codes = sorted(sim.index, key=lambda c: names[c])
chosen_code = st.selectbox(
    "Ek product chuno (type karke search bhi kar sakte ho)",
    codes,
    format_func=lambda c: names[c],
)

recs = sim[chosen_code].drop(chosen_code).nlargest(5)
rec_table = pd.DataFrame({
    "Recommended product": [names[c] for c in recs.index],
    "Similarity %": (recs.values * 100).round(0),
})
st.dataframe(rec_table, use_container_width=True, hide_index=True)