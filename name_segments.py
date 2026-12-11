import pandas as pd

rfm = pd.read_parquet("rfm.parquet")

names = {
    2: "Champions",
    1: "Promising",
    3: "At Risk",
    0: "Lost",
}

actions = {
    "Champions": "Reward them: loyalty perks, early access to new products",
    "Promising": "Nurture them: offers to bring them back for a 2nd and 3rd purchase",
    "At Risk": "Win them back: personalised discount or reminder email",
    "Lost": "Low-cost reactivation only: a cheap email campaign",
}

rfm["Segment"] = rfm["Cluster"].map(names)
rfm["Action"] = rfm["Segment"].map(actions)

print(rfm["Segment"].value_counts())
rfm.to_parquet("rfm.parquet")
print("Done! Segment names save ho gaye.")