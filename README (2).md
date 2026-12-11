# Retail Sales Assistant for Shop Owners

> Hackathon submission for the \*\*Retail Data Challenge\*\* (AiNexus Club, Synapse 8).
> Team:\[Tech tribe] · Members: \[Vidhi Agrawal,Vartali Patidar,Tanvi Choudhary]

A Streamlit web app that turns a raw transaction export into clear answers for a small-shop owner:
what sells, when it sells, and what to do about it this season.

## The problem

A small-business owner has transaction exports but no clear picture of sales performance, product
demand, repeat customers or data reliability. The challenge asks us to pick an owner decision, build the
analysis behind it, and be honest about what the data can and cannot tell us.

**Our decision:** *"What should I push this season, and how do I move the slow products?"*

## Dataset

[UCI Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii): real transactions of a
UK-based online giftware retailer, 1 Dec 2009 to 9 Dec 2011 (about 1.07 million rows).
Licensed CC BY 4.0. Citation: Chen, D. (2012). *Online Retail II*. UCI Machine Learning Repository.
https://doi.org/10.24432/C5CG6D

## What the app does

|Page|What the shop owner gets|
|-|-|
|**\[Other pages: Gallery, ...]**|**\[TODO: one line per page]**|
|**Recommendations**|Season-based advice, described below|

### Recommendations page

* **Season selector.** UK seasons (Winter Dec-Feb, Spring Mar-May, Summer Jun-Aug, Autumn Sep-Nov). The app opens on the current season.
* **Shop snapshot.** Revenue, orders, average order value and units per month for the chosen season.
* **Trending products.** Products with real history that sell at 1.3x or more of their usual monthly pace in the season, ranked by season revenue.
* **Ads popup.** Opens when the page opens. Each ad shows a product photo, a short description, the price, and a **Trending** badge for trending products. Photos come from the `product\_images/` folder, and a placeholder is shown when no photo exists.
* **Coupons popup.** Four ready coupons (`FIRSTBUY` 10% off the first order, `FREEDEL600` free delivery above £600, `COMBO5` extra 5% on combos, `BIG15` 15% off above £1,000) and a small checker to test a code against a basket.
* **Combo of the season.** A trending product paired with a slow mover at 10% off. The partner is the slow product most often bought in the same order as the trending one.
* **More combos.** Four more pairs, each with its own discount, the old price crossed out and the new price shown.
* **When to run the offers.** Average revenue by month inside the season, so offers start before the busy month.
* **Clear the shelf.** Slow sellers with a suggested clearance discount and price.
* **Get ready for next season.** Products that will sell faster next season, to stock early.
* **Action plan download.** One CSV with ads, combos, clearance and stock-up lists.

## Data checks and cleaning choices

Done in `clean.py`, which writes `clean.parquet`. The Recommendations page applies a few more filters on top.

|Issue|Choice|Why|
|-|-|-|
|Cancellations (invoice starts with `C`) and returns|Flagged with `IsReturn`, kept out of sales analysis|They are not sales and would lower the totals|
|Zero or negative quantity or price|Dropped from sales|Adjustments, not demand|
|Non-product lines (postage, bank charges, samples, manual, discount, Amazon fee, ...)|Removed with a fixed list|They are fees, not products to promote|
|Product description spaces and case|Trimmed|The same product must be counted once|
|Dec 2011 has only 9 days|Excluded. The analysis uses 24 full months, Dec 2009 to Nov 2011|A partial month would distort seasons|
|Missing customer ID|**\[TODO: say how clean.py treats it]**|Customer-level views cannot use these rows|

## How the recommendations are made

* **Seasonal lift** = units per month inside the season divided by units per month in the other seasons. A product counts as seasonal at 1.3x or more.
* **Trending** = at least 200 units sold overall, sold in this season, seasonal products first, then by season revenue.
* **Slow mover** = at least 100 units overall and in the bottom quarter for units sold in this season. Products that are quiet only because they belong to another season are left out.
* **Price** = the median unit price paid for the product in the data.
* **Combo price** = (price A + price B) x (1 - discount).

## Limitations (what this data cannot tell us)

* **Profit.** There are no cost prices, so we cannot say whether a discount still earns money. Check the margin before using any discount.
* **Stock.** There are no stock levels or supplier lead times, so the stock-up list says what to look at, not how much to order.
* **Combo impact.** We cannot know how many extra sales a combo or coupon creates. We suggest running it for a short period and comparing sales before and after.
* **Representativeness.** One UK online giftware retailer over two years, so the patterns may not hold for other shops.
* **Photos and descriptions.** The data has none. Descriptions are generated from product-name keywords and photos are added by hand.
* **Coupons.** The coupon rules are examples for the shop owner to adjust, not results found in the data.

## Run it locally

```bash
pip install streamlit pandas plotly pyarrow openpyxl

# 1. get the raw data (official UCI archive)
python3 scripts/fetch\_raw\_dataset.py

# 2. clean it, this writes clean.parquet
python clean.py

# 3. start the app from the project folder
streamlit run \[MAIN\_FILE].py
```

Needs Streamlit 1.37 or newer (the popups use `st.dialog`).

To show real product photos, put images in `product\_images/`. The file name is the product name in
lower case with spaces and symbols turned into `\_`, for example `white\_hanging\_heart\_t\_light\_holder.jpg`.

## Project structure

```
\[MAIN\_FILE].py            # app entry point
pages/
  3\_Recommendations.py    # this page
  \[other pages]
clean.py                  # raw data -> clean.parquet
product\_images/           # optional product photos
data/raw/                 # original UCI archive, unmodified
scripts/fetch\_raw\_dataset.py
```

## Tech stack

Python, pandas, Plotly, Streamlit, Parquet (pyarrow).

## Team

**\[VIDHI AGARWAL]** · **\[VARTALI PATIDAR]** · **\[TANVI CHOUDHARY]**

## Credits

Dataset: UCI Online Retail II, CC BY 4.0.

