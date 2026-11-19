"""Simple linear regression model for the dummy Titanic dataset.

Predicts passenger fare from age and passenger class. This is an illustrative
example; the 10-row dataset is too small for meaningful conclusions.
"""

from pathlib import Path

import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer

DATA_PATH = Path(__file__).with_name("titanic_dummy_dataset.csv")

# Load the data and select numeric predictors and target.
df = pd.read_csv(DATA_PATH)
X = df[["Age", "Pclass"]]
y = df["Fare"]

# Impute the missing age value, then fit a linear regression model.
model = make_pipeline(
    SimpleImputer(strategy="median"),
    LinearRegression(),
)

# A small holdout split is used only to demonstrate evaluation.
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.3, random_state=42
)
model.fit(X_train, y_train)
predictions = model.predict(X_test)

print("Coefficients (Age, Pclass):", model.named_steps["linearregression"].coef_)
print("Intercept:", model.named_steps["linearregression"].intercept_)
print("Mean absolute error:", mean_absolute_error(y_test, predictions))
print("R² score:", r2_score(y_test, predictions))

# Fit on all rows if you want a model trained on the full dummy dataset.
model.fit(X, y)
