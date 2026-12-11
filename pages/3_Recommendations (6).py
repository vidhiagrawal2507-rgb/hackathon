import base64
import calendar
import datetime
import html
import re
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
GBP_TO_INR = 120

st.set_page_config(page_title="Recommendations", layout="wide")
st.title("Recommendations")
st.caption("What to push this season, and one combo that helps a slow product ride on a trending one.")

# UK seasons, because the data is a UK retailer's sales.
SEASONS = {
    "Winter": (12, 1, 2),
    "Spring": (3, 4, 5),
    "Summer": (6, 7, 8),
    "Autumn": (9, 10, 11),
}
DISCOUNT = 0.10          # combo discount
MIN_HISTORY = 200        # a trending product must have sold at least this many units overall
MIN_SLOW_HISTORY = 100   # a slow mover must still be a real product, not a one-off
SEASONAL_LIFT = 1.3      # "seasonal" = sells at least 1.3x its usual monthly pace in the season

# Lines in the data that are fees or adjustments, not products.
NOT_PRODUCTS = {
    "postage", "dotcom postage", "manual", "discount", "carriage", "samples", "amazon fee",
    "bank charges", "adjust bank charges", "cruk commission", "next day carriage",
    "adjustment", "test", "nan", "",
}


def season_of(month):
    for name, months in SEASONS.items():
        if month in months:
            return name


@st.cache_resource
def load_sales():
    df = pd.read_parquet("clean.parquet")
    sales = df[(~df["IsReturn"]) & (df["Quantity"] > 0) & (df["Revenue"] > 0)].copy()
    sales["Revenue"] = sales["Revenue"] * GBP_TO_INR
    sales["Description"] = sales["Description"].astype(str).str.strip()
    sales = sales[~sales["Description"].str.lower().isin(NOT_PRODUCTS)]
    sales["M"] = sales["InvoiceDate"].dt.to_period("M")
    # the same 24 full months the Gallery uses (Dec 2011 has only 9 days)
    sales = sales[(sales["M"] >= pd.Period("2009-12", "M")) & (sales["M"] <= pd.Period("2011-11", "M"))]
    price = (sales["Revenue"] / sales["Quantity"]).groupby(sales["Description"]).median().round(2)
    return sales, price


@st.cache_data
def analyse(season):
    """One row per product: units and revenue in this season, overall units, and the seasonal lift."""
    sales, _ = load_sales()
    months = sorted(sales["M"].unique())
    in_season = [m for m in months if m.month in SEASONS[season]]
    n_in, n_out = len(in_season), len(months) - len(in_season)

    s = sales[sales["M"].isin(in_season)]
    t = pd.DataFrame({"units_total": sales.groupby("Description")["Quantity"].sum()})
    t["units_season"] = s.groupby("Description")["Quantity"].sum()
    t["revenue_season"] = s.groupby("Description")["Revenue"].sum()
    t = t.fillna(0)
    t["rate_season"] = t["units_season"] / max(n_in, 1)
    rate_other = (t["units_total"] - t["units_season"]) / max(n_out, 1)
    t["lift"] = (t["rate_season"] / rate_other.where(rate_other > 0)).fillna(10.0).clip(upper=10.0)
    t.loc[t["units_season"] == 0, "lift"] = 0.0
    return t


@st.cache_data
def trending(season):
    t = analyse(season)
    pool = t[(t["units_total"] >= MIN_HISTORY) & (t["units_season"] > 0)].copy()
    pool["seasonal"] = pool["lift"] >= SEASONAL_LIFT
    # genuinely seasonal products first, then the rest by season revenue
    return pool.sort_values(["seasonal", "revenue_season"], ascending=[False, False]).head(5)


@st.cache_data
def partners(season, hero):
    """Slow movers for this season, best partners (most often bought with the hero) first."""
    t = analyse(season)
    base = t[(t["units_total"] >= MIN_SLOW_HISTORY) & (t["units_season"] > 0) & (t.index != hero)]
    cutoff = base["units_season"].quantile(0.25)
    slow = base[base["units_season"] <= cutoff]
    # not slow only because it belongs to another season
    steady = slow[slow["lift"] >= 0.7]
    slow = steady if len(steady) >= 5 else slow

    sales, _ = load_sales()
    s = sales[sales["InvoiceDate"].dt.month.isin(SEASONS[season])]
    invoices = s.loc[s["Description"] == hero, "Invoice"].unique()
    together = (
        s[s["Invoice"].isin(invoices) & s["Description"].isin(slow.index)]
        .groupby("Description")["Invoice"].nunique()
    )
    slow = slow.copy()
    slow["together"] = together.reindex(slow.index).fillna(0).astype(int)
    return slow.sort_values(["toget"
    "her", "units_season"], ascending=[False, True]).head(10)


def gbp(x):
    return f"₹{x:,.2f}"



# ---------------------------------------------------------------- ads helpers
IMAGE_DIR = Path("product_images")   # put photos here, named like the product (see README note on the page)
N_EXTRA_ADS = 3                      # seasonal products added after the trending ones

SEASON_STYLE = {                     # (background, accent, emoji)
    "Winter": ("#e8f1fb", "#2b6cb0", "❄️"),
    "Spring": ("#eaf7ea", "#2f855a", "🌸"),
    "Summer": ("#fff6dd", "#d69e2e", "☀️"),
    "Autumn": ("#fdeede", "#c05621", "🍂"),
}

# keyword in product name -> (emoji, short pitch). First match wins.
BLURBS = [
    ("christmas", "🎄", "Festive decoration that brings the holiday mood home."),
    ("xmas", "🎄", "Festive decoration that brings the holiday mood home."),
    ("advent", "🎄", "Count down to the holidays in style."),
    ("snow", "❄️", "Cosy winter piece for a warm, bright home."),
    ("heart", "💖", "A lovely gift idea, pretty and easy to give."),
    ("candle", "🕯️", "Soft light for a warm and relaxing room."),
    ("lantern", "🏮", "Gentle glow for the home or the garden."),
    ("tea", "🍵", "Perfect for a slow afternoon with friends."),
    ("mug", "☕", "A daily favourite for tea and coffee lovers."),
    ("cup", "☕", "A daily favourite for tea and coffee lovers."),
    ("bag", "👜", "Handy and stylish, ready for everyday use."),
    ("lunch", "🥪", "Pack your meal in a fun, practical way."),
    ("garden", "🌿", "Brighten up your garden or balcony."),
    ("flower", "🌼", "Fresh floral look that lifts any space."),
    ("bird", "🐦", "Charming bird theme for decor and gifts."),
    ("bunting", "🎉", "Instant party mood for any room."),
    ("cake", "🍰", "Baking and party favourite."),
    ("jar", "🫙", "Useful storage with a pretty finish."),
    ("box", "🎁", "Neat storage or gift packing, pick your use."),
    ("frame", "🖼️", "Show off your favourite memories."),
    ("clock", "⏰", "Stylish way to keep time."),
    ("lamp", "💡", "Warm light with a decorative touch."),
    ("light", "💡", "Warm light with a decorative touch."),
    ("paper", "📄", "Handy craft and party essential."),
    ("card", "💌", "Say it with a pretty card."),
]


def _slug(name):
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _blurb(name, units, season):
    low = name.lower()
    for key, emoji, text in BLURBS:
        if key in low:
            return emoji, text
    return "🛍️", f"A customer favourite this {season.lower()}, {units:,} units sold."


def product_image_uri(name, season):
    """Photo from product_images/ if there is one, otherwise a clean generated placeholder."""
    slug = _slug(name)
    if IMAGE_DIR.exists():
        for ext in ("jpg", "jpeg", "png", "webp"):
            f = IMAGE_DIR / f"{slug}.{ext}"
            if f.exists():
                mime = "jpeg" if ext == "jpg" else ext
                return f"data:image/{mime};base64," + base64.b64encode(f.read_bytes()).decode()
    bg, accent, _ = SEASON_STYLE[season]
    emoji, _ = _blurb(name, 0, season)
    svg = (
        "<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'>"
        f"<rect width='300' height='300' fill='{bg}'/>"
        f"<circle cx='150' cy='150' r='95' fill='white' opacity='0.7'/>"
        f"<text x='150' y='185' font-size='100' text-anchor='middle'>{emoji}</text>"
        "</svg>"
    )
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


@st.cache_data
def ads_for(season):
    """Trending products first, then a few more products that are clearly seasonal."""
    t = analyse(season)
    top_ = trending(season)
    extra = t[(t["units_total"] >= MIN_HISTORY) & (t["units_season"] > 0)
              & (t["lift"] >= SEASONAL_LIFT) & (~t.index.isin(top_.index))]
    extra = extra.sort_values("revenue_season", ascending=False).head(N_EXTRA_ADS)
    ads = pd.concat([top_.assign(is_trending=True), extra.assign(is_trending=False)])
    return ads


def ad_card_html(name, units, price_value, is_trending, season):
    _, accent, _ = SEASON_STYLE[season]
    _, text = _blurb(name, units, season)
    img = product_image_uri(name, season)
    badge = (
        f"<span style='background:#e53e3e;color:white;font-weight:700;font-size:12px;"
        f"padding:3px 10px;border-radius:999px;'>🔥 Trending</span>"
        if is_trending else
        f"<span style='background:{accent};color:white;font-weight:700;font-size:12px;"
        f"padding:3px 10px;border-radius:999px;'>{SEASON_STYLE[season][2]} {season} pick</span>"
    )
    return f"""
<div style="display:flex;gap:16px;align-items:center;border:1px solid rgba(128,128,128,.35);
            border-radius:14px;padding:14px;margin-bottom:14px;">
  <img src="{img}" style="width:120px;height:120px;object-fit:cover;border-radius:10px;flex-shrink:0;">
  <div style="display:flex;flex-direction:column;gap:6px;min-width:0;">
    <div>{badge}</div>
    <div style="font-weight:700;font-size:16px;line-height:1.25;">{html.escape(name)}</div>
    <div style="opacity:.8;font-size:14px;">{html.escape(text)}</div>
    <div style="font-weight:800;font-size:20px;color:{accent};">{gbp(price_value)}</div>
  </div>
</div>"""



# ---------------------------------------------------------------- popups (ads + coupons)
_dialog = getattr(st, "dialog", None) or getattr(st, "experimental_dialog")

COUPONS = [
    {"code": "FIRSTBUY", "icon": "🎉", "title": "First order: 10% off",
     "desc": "10% off the whole basket for customers buying with us for the first time."},
    {"code": "FREEDEL600", "icon": "🚚", "title": "Free delivery above £600",
     "desc": "Spend £600 or more in one order and delivery is free."},
    {"code": "COMBO5", "icon": "🧩", "title": "Extra 5% off any combo",
     "desc": "Buy any combo from this page and get another 5% off on top of the combo discount."},
    {"code": "BIG15", "icon": "💎", "title": "15% off orders above £1,000",
     "desc": "Big baskets get 15% off. Good for shops buying in bulk."},
]


def coupon_result(code, total, first_order, has_combo):
    code = code.strip().upper()
    if code == "FIRSTBUY":
        if not first_order:
            return False, "FIRSTBUY works only on a customer's first order."
        return True, f"10% off applied. You save {gbp(total * 0.10)}, new total {gbp(total * 0.90)}."
    if code == "FREEDEL600":
        if total < 600:
            return False, f"Add {gbp(600 - total)} more to get free delivery."
        return True, "Free delivery applied."
    if code == "COMBO5":
        if not has_combo:
            return False, "COMBO5 needs at least one combo in the basket."
        return True, f"Extra 5% off applied. You save {gbp(total * 0.05)}, new total {gbp(total * 0.95)}."
    if code == "BIG15":
        if total < 1000:
            return False, f"Add {gbp(1000 - total)} more to unlock 15% off."
        return True, f"15% off applied. You save {gbp(total * 0.15)}, new total {gbp(total * 0.85)}."
    return False, "This coupon code is not valid."


@_dialog("📢 Ads for this season", width="large")
def ads_dialog(season):
    st.caption("Products marked Trending are the top sellers right now. Close this window with the X.")
    ads = ads_for(season)
    cols = st.columns(2)
    for i, (name, row) in enumerate(ads.iterrows()):
        with cols[i % 2]:
            st.markdown(
                ad_card_html(name, int(row["units_season"]), float(price[name]), bool(row["is_trending"]), season),
                unsafe_allow_html=True,
            )
    with st.expander("How to add real product photos"):
        st.markdown(
            f"""
Put a photo in the **`{IMAGE_DIR}/`** folder next to this app. The file name is the product name in lower case, with
spaces and symbols turned into `_`. Example: `WHITE HANGING HEART T-LIGHT HOLDER` becomes
`white_hanging_heart_t_light_holder.jpg`. Supported: jpg, jpeg, png, webp. Products without a photo show a placeholder.
"""
        )


@_dialog("🎟️ Discount coupons", width="large")
def coupons_dialog():
    st.caption("Copy a code with the icon on the right of the code box. Close this window with the X.")
    cols = st.columns(2)
    for i, c in enumerate(COUPONS):
        with cols[i % 2].container(border=True):
            st.markdown(f"**{c['icon']} {c['title']}**")
            st.write(c["desc"])
            st.code(c["code"], language=None)
    st.divider()
    st.markdown("**Try a coupon**")
    c1, c2 = st.columns(2)
    code = c1.text_input("Coupon code", key="coupon_code")
    total = c2.number_input("Basket total (₹)", min_value=0.0, value=650.0, step=10.0, key="coupon_total")
    f1, f2 = st.columns(2)
    first_order = f1.checkbox("First order", key="coupon_first")
    has_combo = f2.checkbox("A combo is in the basket", key="coupon_combo")
    if code:
        ok, msg = coupon_result(code, total, first_order, has_combo)
        (st.success if ok else st.warning)(msg)


# ---------------------------------------------------------------- more combos
COMBO_DISCOUNTS = [15, 20, 12, 8]   # one discount per extra combo, in %


def more_combos(season, top_names, main_hero, main_partner):
    """Up to 4 extra pairs: each other trending product with its best slow partner, no partner used twice."""
    used, out = {main_partner}, []
    for h_name in [n for n in top_names if n != main_hero]:
        opts = partners(season, h_name)
        opts = opts[~opts.index.isin(used)]
        if opts.empty:
            continue
        out.append((h_name, opts.index[0]))
        used.add(opts.index[0])
        if len(out) == len(COMBO_DISCOUNTS):
            break
    return out


def combo_card_html(hero_name, partner_name, hero_price, partner_price, pct, season):
    _, accent, _ = SEASON_STYLE[season]
    separate = hero_price + partner_price
    new = round(separate * (1 - pct / 100), 2)
    img = lambda n: (f"<img src='{product_image_uri(n, season)}' "
                     "style='width:72px;height:72px;object-fit:cover;border-radius:8px;'>")
    return f"""
<div style="border:1px solid rgba(128,128,128,.35);border-radius:14px;padding:14px;margin-bottom:14px;">
  <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;">
    <span style="background:{accent};color:white;font-weight:700;font-size:12px;padding:3px 10px;border-radius:999px;">
      {pct}% OFF</span>
  </div>
  <div style="display:flex;gap:10px;align-items:center;">
    {img(hero_name)}<span style="font-size:22px;font-weight:700;">+</span>{img(partner_name)}
  </div>
  <div style="font-size:14px;margin-top:8px;line-height:1.3;">
    <b>{html.escape(hero_name)}</b> ({gbp(hero_price)})<br>+ <b>{html.escape(partner_name)}</b> ({gbp(partner_price)})
  </div>
  <div style="margin-top:8px;">
    <span style="text-decoration:line-through;opacity:.6;font-size:16px;">{gbp(separate)}</span>
    <span style="font-weight:800;font-size:22px;color:{accent};margin-left:8px;">{gbp(new)}</span>
  </div>
</div>"""



# ---------------------------------------------------------------- shop-owner helpers
CLEARANCE_TIERS = [20, 20, 20, 15, 15, 15, 10, 10]   # suggested clearance discount in %, slowest first


@st.cache_data
def slow_movers(season):
    """Real products that sell slowly in this season (and are not just quiet because they belong elsewhere)."""
    t = analyse(season)
    base = t[(t["units_total"] >= MIN_SLOW_HISTORY) & (t["units_season"] > 0)]
    slow = base[base["units_season"] <= base["units_season"].quantile(0.25)]
    steady = slow[slow["lift"] >= 0.7]
    slow = steady if len(steady) >= 5 else slow
    return slow.sort_values("units_season").head(len(CLEARANCE_TIERS))


@st.cache_data
def next_season_picks(next_season):
    """Products that clearly sell more in the coming season: the ones to stock before it starts."""
    t = analyse(next_season)
    pool = t[(t["units_total"] >= MIN_HISTORY) & (t["units_season"] > 0) & (t["lift"] >= SEASONAL_LIFT)]
    return pool.sort_values("revenue_season", ascending=False).head(8)


# ---------------------------------------------------------------- page
today_season = season_of(datetime.date.today().month)
season = st.radio("Season", list(SEASONS), index=list(SEASONS).index(today_season), horizontal=True)
st.caption(
    "Seasons are UK seasons: Winter is Dec to Feb, Spring Mar to May, Summer Jun to Aug, Autumn Sep to Nov. "
    "Each season pools both years of data."
)

try:
    sales, price = load_sales()
    top = trending(season)
except Exception as e:
    st.error("This page reads clean.parquet. Run python clean.py first, and open the app from the project folder.")
    st.exception(e)
    st.stop()

if top.empty:
    st.warning("No products found for this season.")
    st.stop()

# ---- popups: ads open by themselves when the page is opened, both can be reopened with the buttons
b1, b2, _ = st.columns([1, 1, 4])
open_ads = b1.button("📢 View ads", use_container_width=True)
open_coupons = b2.button("🎟️ Coupons", use_container_width=True)
if open_coupons:
    coupons_dialog()
elif open_ads or not st.session_state.get("ads_shown"):
    st.session_state["ads_shown"] = True
    ads_dialog(season)

# ---- shop snapshot for the chosen season
sales_s = sales[sales["InvoiceDate"].dt.month.isin(SEASONS[season])]
n_m = max(sales_s["M"].nunique(), 1)
k1, k2, k3, k4 = st.columns(4)
k1.metric(f"{season} revenue / month", gbp(sales_s["Revenue"].sum() / n_m))
k2.metric("Orders / month", f"{sales_s['Invoice'].nunique() / n_m:,.0f}")
k3.metric("Average order value", gbp(sales_s.groupby("Invoice")["Revenue"].sum().mean()))
k4.metric("Units sold / month", f"{sales_s['Quantity'].sum() / n_m:,.0f}")
st.caption("Monthly averages for this season, with both years pooled.")

# ---- 1. trending products
st.header(f"Trending this {season.lower()}")
table = top.reset_index().rename(columns={"Description": "Product"})
table["Unit price"] = table["Product"].map(price)
left, right = st.columns([3, 2])
with left:
    st.dataframe(
        table[["Product", "units_season", "revenue_season", "lift", "Unit price"]],
        hide_index=True,
        column_config={
            "units_season": st.column_config.NumberColumn("Units sold", format="%d"),
            "revenue_season": st.column_config.NumberColumn("Revenue", format="₹%d"),
            "lift": st.column_config.NumberColumn("Pace vs usual", format="%.1fx",
                                                  help="Monthly units in this season divided by monthly units in the other seasons."),
            "Unit price": st.column_config.NumberColumn("Unit price", format="₹%.2f"),
        },
    )
with right:
    fig = px.bar(table.iloc[::-1], x="revenue_season", y="Product", orientation="h",
                 labels={"revenue_season": "Revenue in season (₹)", "Product": ""})
    fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig)

# ---- 2. combos side by side: combo of the season on the left, more combos on the right
left, right = st.columns(2, gap="large")

with left:
    st.header("Combo of the season")
    st.write(
        f"A trending product paired with a slow mover, **{int(DISCOUNT * 100)}% off** when the customer buys both. "
        "The trending product brings the customer in, and the discount gives the slow one a reason to go along."
    )

    hero = top.index[0]
    with st.expander("Change the pair"):
        hero = st.selectbox("Trending product", list(top.index), index=0)
        options = partners(season, hero)
        if options.empty:
            st.info("No slow movers found for this product.")
            st.stop()
        partner = st.selectbox(
            "Slow product",
            list(options.index),
            index=0,
            key=f"partner_{season}_{hero}",
            format_func=lambda p: f"{p}  ({int(options.loc[p, 'together'])} shared orders)",
        )

    h, p = top.loc[hero], options.loc[partner]
    p_hero, p_partner = float(price[hero]), float(price[partner])
    separate = p_hero + p_partner
    combo = round(separate * (1 - DISCOUNT), 2)
    saving = round(separate - combo, 2)

    with st.container(border=True):
        a, plus, b = st.columns([5, 1, 5])
        with a:
            st.caption("TRENDING")
            st.subheader(hero)
            st.write(f"{gbp(p_hero)} each")
            st.write(f"{int(h['units_season']):,} units this {season.lower()}, "
                     f"selling at {h['lift']:.1f}x its usual monthly pace.")
        with plus:
            st.markdown("<h1 style='text-align:center;margin-top:2rem'>+</h1>", unsafe_allow_html=True)
        with b:
            st.caption("SLOW MOVER")
            st.subheader(partner)
            st.write(f"{gbp(p_partner)} each")
            st.write(f"Only {p['rate_season']:.1f} units a month this {season.lower()}, "
                     f"{int(p['units_season']):,} in total.")
        st.divider()
        m1, m2, m3 = st.columns(3)
        m1.metric("Bought separately", gbp(separate))
        m2.metric(f"Combo price ({int(DISCOUNT * 100)}% off)", gbp(combo))
        m3.metric("Customer saves", gbp(saving))

    st.subheader("Why this pair")
    together = int(p["together"])
    if together > 0:
        st.write(f"- **{together:,} orders** in this season already contained both products, so customers do buy them together.")
    else:
        st.write("- No order in this season contained both products, so this is a fresh pairing. Treat it as a test.")
    st.write(f"- **{hero}** is one of the top sellers this {season.lower()}, so many customers will see the combo.")
    st.write(f"- **{partner}** sells slowly now, so the combo gives it extra exposure without cutting its own price.")
    st.write(f"- Each combo sold gives up {gbp(saving)} of revenue against buying the two separately.")

with right:
    st.header("More combos this season")
    st.caption("Each combo has its own discount. The crossed price is what the two cost separately.")
    extra_combos = more_combos(season, list(top.index), hero, partner)
    for i, (h_name, p_name) in enumerate(extra_combos):
        st.markdown(
            combo_card_html(h_name, p_name, float(price[h_name]), float(price[p_name]),
                            COMBO_DISCOUNTS[i], season),
            unsafe_allow_html=True,
        )
    if len(extra_combos) < 4:
        st.info("Fewer than 4 extra pairs could be built for this season from the data.")


# ---- when to run the offers
st.header("When to run the offers")
mrev = sales_s.groupby("M")["Revenue"].sum()
by_month = mrev.groupby(mrev.index.month).mean().reindex(list(SEASONS[season])).dropna()
month_df = pd.DataFrame({"Month": [calendar.month_name[m] for m in by_month.index],
                         "Average revenue (₹)": by_month.round(0).values})
c_chart, c_text = st.columns([3, 2])
with c_chart:
    fig_m = px.bar(month_df, x="Month", y="Average revenue (₹)")
    fig_m.update_layout(height=260, margin=dict(l=0, r=0, t=10, b=0))
    st.plotly_chart(fig_m)
with c_text:
    best, worst = month_df.loc[month_df["Average revenue (₹)"].idxmax()], month_df.loc[month_df["Average revenue (₹)"].idxmin()]
    st.write(f"**{best['Month']}** is the busiest month of {season.lower()}. Start the ads and combos a little "
             "before it, so customers see them when demand is rising.")
    st.write(f"**{worst['Month']}** is the quietest. A coupon or clearance sale fits here to keep orders coming.")

# ---- clearance + next season
col_clear, col_next = st.columns(2, gap="large")

slow_df = slow_movers(season)
clear = pd.DataFrame({
    "Product": slow_df.index,
    "Units this season": slow_df["units_season"].astype(int).values,
    "Usual price": [float(price[n]) for n in slow_df.index],
    "Discount %": CLEARANCE_TIERS[: len(slow_df)],
})
clear["Clearance price"] = (clear["Usual price"] * (1 - clear["Discount %"] / 100)).round(2)

with col_clear:
    st.header("Clear the shelf")
    st.caption(f"Slow sellers this {season.lower()}. The slowest get the biggest discount.")
    st.dataframe(
        clear, hide_index=True,
        column_config={
            "Usual price": st.column_config.NumberColumn(format="₹%.2f"),
            "Clearance price": st.column_config.NumberColumn(format="₹%.2f"),
            "Discount %": st.column_config.NumberColumn(format="%d%%"),
        },
    )

next_season = list(SEASONS)[(list(SEASONS).index(season) + 1) % 4]
nxt_df = next_season_picks(next_season)
nxt = pd.DataFrame({
    "Product": nxt_df.index,
    "Expected units / month": nxt_df["rate_season"].round(0).astype(int).values,
    "Pace vs usual": nxt_df["lift"].round(1).values,
    "Unit price": [float(price[n]) for n in nxt_df.index],
})

with col_next:
    st.header(f"Get ready for {next_season.lower()}")
    st.caption(f"Products that sell clearly faster in {next_season.lower()}. Order them before the season starts.")
    st.dataframe(
        nxt, hide_index=True,
        column_config={
            "Pace vs usual": st.column_config.NumberColumn(format="%.1fx"),
            "Unit price": st.column_config.NumberColumn(format="₹%.2f"),
        },
    )
st.caption("The data has no stock levels or supplier lead times, so check what you already have before ordering "
           "or discounting. Without cost prices, make sure each discount still leaves you a margin.")

# ---- action plan download
plan = pd.concat([
    pd.DataFrame({"Section": "Trending: feature in ads", "Product": table["Product"],
                  "Price (₹)": table["Unit price"], "Note": "Pace vs usual " + table["lift"].round(1).astype(str) + "x"}),
    pd.DataFrame({"Section": "Combo", "Product": [f"{a} + {b}" for a, b in [(hero, partner)] + extra_combos],
                  "Price (₹)": [combo] + [round((float(price[a]) + float(price[b])) * (1 - COMBO_DISCOUNTS[i] / 100), 2)
                                          for i, (a, b) in enumerate(extra_combos)],
                  "Note": [f"{int(DISCOUNT * 100)}% off"] + [f"{COMBO_DISCOUNTS[i]}% off" for i in range(len(extra_combos))]}),
    pd.DataFrame({"Section": "Clearance", "Product": clear["Product"], "Price (₹)": clear["Clearance price"],
                  "Note": clear["Discount %"].astype(str) + "% off"}),
    pd.DataFrame({"Section": f"Stock before {next_season.lower()}", "Product": nxt["Product"],
                  "Price (₹)": nxt["Unit price"], "Note": nxt["Expected units / month"].astype(str) + " units / month expected"}),
], ignore_index=True)
st.download_button(f"⬇️ Download the {season.lower()} action plan (CSV)", plan.to_csv(index=False).encode("utf-8"),
                   file_name=f"action_plan_{season.lower()}.csv", mime="text/csv")

with st.expander("How the picks are made"):
    st.markdown(
        f"""
**Trending.** Products that sold at least {MIN_HISTORY} units overall and sold in this season. Products selling at
{SEASONAL_LIFT}x or more of their usual monthly pace come first, ranked by revenue in the season. If fewer than 5
qualify, the best sellers of the season fill the rest.

**Slow mover.** Products with some history ({MIN_SLOW_HISTORY}+ units overall) that sit in the bottom quarter for units sold in
this season, leaving out products that are quiet only because they belong to another season. From these, the product
most often bought in the same order as the trending one is picked first.

**Price.** The typical unit price paid for each product in the data.
"""
    )

st.info(
    "What this data cannot tell us: profit, because there are no cost prices, so a 10% discount may or may not "
    "pay off. It also cannot tell how many extra sales the combo will create, or how much stock is left. "
    "Run the combo for a short period and compare the two products' sales before and after."
)
