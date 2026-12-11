import pandas as pd

rfm = pd.read_parquet("rfm.parquet")

actions = {
    "Champions": "Reward them: loyalty perks, early access to new products",
    "Promising": "Nurture them: offers to bring them back for a 2nd and 3rd purchase",
    "At Risk": "Win them back: personalised discount or reminder email",
    "Lost": "Low-cost reactivation only: a cheap email campaign",
}

# har cluster ka average Recency aur Monetary
means = rfm.groupby("Cluster")[["Recency", "Monetary"]].mean()

# Recency ke hisaab se: pehle 2 = haal hi me aaye, baaki 2 = purane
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
rfm["Action"] = rfm["Segment"].map(actions)

print(rfm["Segment"].value_counts())
rfm.to_parquet("rfm.parquet")
print("Done! Segment names save ho gaye.")