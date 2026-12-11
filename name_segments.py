import pandas as pd

rfm = pd.read_parquet("rfm.parquet")

names = {
    2: "Champions",
    1: "Promising",
    3: "At Risk",
    0: "Lost",
}

actions = {
    "Champions": "Reward them: festive gift hampers, loyalty points, early access to Diwali sale",
    "Promising": "Nurture them: WhatsApp offers to bring them back for a 2nd and 3rd purchase",
    "At Risk": "Win them back: personalised festive discount coupon on WhatsApp or SMS",
    "Lost": "Low-cost reactivation only: a cheap SMS or WhatsApp broadcast with a festive offer",
}

rfm["Segment"] = rfm["Cluster"].map(names)
rfm["Action"] = rfm["Segment"].map(actions)

print(rfm["Segment"].value_counts())
rfm.to_parquet("rfm.parquet")
print("Done! Segment names save ho gaye.")