import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score

df = pd.read_parquet("clean.parquet")
sales = df[(~df["IsReturn"]) & (df["Quantity"] > 0)
           & (df["CustomerID"].notna())]

end = sales["InvoiceDate"].max()
cutoff = end - pd.Timedelta(days=90)


def make_features(data, asof):
    g = data.groupby("CustomerID").agg(
        Recency=("InvoiceDate", lambda x: (asof - x.max()).days),
        Frequency=("Invoice", "nunique"),
        Monetary=("Revenue", "sum"),
        First=("InvoiceDate", "min"),
    )
    g["Tenure"] = (asof - g["First"]).dt.days
    g["AvgOrderValue"] = g["Monetary"] / g["Frequency"]
    return g.drop(columns="First")


# 1) cutoff tak ka data se features
past = sales[sales["InvoiceDate"] <= cutoff]
X = make_features(past, cutoff)

# 2) label: cutoff ke baad 90 din me wapas nahi aaya = churn (1)
returned = sales[sales["InvoiceDate"] > cutoff]["CustomerID"].unique()
y = (~X.index.isin(returned)).astype(int)
print("Churn rate:", round(y.mean(), 3))

# 3) train aur test
X_tr, X_te, y_tr, y_te = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y
)
model = RandomForestClassifier(n_estimators=200, random_state=42, n_jobs=-1)
model.fit(X_tr, y_tr)

pred = model.predict(X_te)
proba = model.predict_proba(X_te)[:, 1]
print("Accuracy:", round(accuracy_score(y_te, pred), 3))
print("AUC:", round(roc_auc_score(y_te, proba), 3))

imp = pd.Series(model.feature_importances_, index=X.columns)
print("Feature importance:")
print(imp.sort_values(ascending=False).round(3))

# 4) aaj ke customers ka churn risk
X_now = make_features(sales, end)
out = pd.DataFrame({
    "CustomerID": X_now.index,
    "ChurnRisk": model.predict_proba(X_now)[:, 1],
})
out.to_parquet("churn.parquet")
print("Done! churn.parquet ban gayi.")