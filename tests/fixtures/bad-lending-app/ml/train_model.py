import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
df = pd.read_csv("loans.csv")
features = ["income", "age", "gender", "pincode", "existing_emi"]
model = GradientBoostingClassifier().fit(df[features], df["default"])
