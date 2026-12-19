
import numpy as np
import pandas as pd

from sklearn.datasets import make_classification, make_regression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    confusion_matrix,
    accuracy_score,
    precision_score,
    recall_score,
    mean_absolute_error,
    mean_squared_error
)

X, y = make_classification(
    n_samples=3000,
    n_features=10,
    n_informative=7,
    n_redundant=2,
    weights=[0.85, 0.15],
    random_state=42
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

model = make_pipeline(
    StandardScaler(),
    LogisticRegression(
        max_iter=1000,
        class_weight="balanced"
    )
)

model.fit(X_train, y_train)

predictions = model.predict(X_test)
probabilities = model.predict_proba(X_test)[:, 1]

tn, fp, fn, tp = confusion_matrix(
    y_test, predictions
).ravel()

print("Classification Performance")
print("Accuracy:", accuracy_score(y_test, predictions))
print("Precision:", precision_score(y_test, predictions))
print("Recall:", recall_score(y_test, predictions))
print("True Negatives:", tn)
print("False Positives:", fp)
print("False Negatives:", fn)
print("True Positives:", tp)

results = pd.DataFrame(X_test, columns=[
    f"Feature_{i}" for i in range(X_test.shape[1])
])

results["Actual"] = y_test
results["Predicted"] = predictions
results["Probability"] = probabilities
results["Correct"] = results["Actual"] == results["Predicted"]

results["Confidence"] = np.where(
    results["Predicted"] == 1,
    results["Probability"],
    1 - results["Probability"]
)

errors = results[~results["Correct"]]

print("\nMisclassified Observations:")
print(errors.head(10))

print("\nMost Confident Errors:")
print(errors.sort_values(
    "Confidence", ascending=False
).head(10))

results["Feature_0_Group"] = pd.qcut(
    results["Feature_0"],
    q=4,
    duplicates="drop"
)

group_analysis = results.groupby(
    "Feature_0_Group",
    observed=True
).agg(
    Samples=("Correct", "count"),
    Accuracy=("Correct", "mean"),
    Error_Count=("Correct", lambda x: (~x).sum())
)

print("\nGroup Error Analysis:")
print(group_analysis)

# Regression error analysis
X_reg, y_reg = make_regression(
    n_samples=1500,
    n_features=6,
    noise=30,
    random_state=42
)

X_train_reg, X_test_reg, y_train_reg, y_test_reg = train_test_split(
    X_reg, y_reg, test_size=0.2, random_state=42
)

reg_model = Ridge(alpha=1.0)
reg_model.fit(X_train_reg, y_train_reg)

reg_predictions = reg_model.predict(X_test_reg)
residuals = y_test_reg - reg_predictions

reg_results = pd.DataFrame({
    "Actual": y_test_reg,
    "Predicted": reg_predictions,
    "Residual": residuals,
    "Absolute_Error": np.abs(residuals)
})

print("\nRegression MAE:", mean_absolute_error(
    y_test_reg, reg_predictions
))
print("Regression RMSE:", np.sqrt(mean_squared_error(
    y_test_reg, reg_predictions
)))

print("\nLargest Regression Errors:")
print(reg_results.nlargest(10, "Absolute_Error"))
