
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    confusion_matrix,
    ConfusionMatrixDisplay,
    classification_report
)

X, y = make_classification(
    n_samples=2500,
    n_features=12,
    n_informative=8,
    n_redundant=2,
    weights=[0.85, 0.15],
    random_state=42
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

model = make_pipeline(
    StandardScaler(),
    LogisticRegression(max_iter=1000, class_weight="balanced")
)

model.fit(X_train, y_train)

predictions = model.predict(X_test)
probabilities = model.predict_proba(X_test)[:, 1]

print("Classification Report:")
print(classification_report(y_test, predictions))

cm = confusion_matrix(y_test, predictions)

ConfusionMatrixDisplay(
    confusion_matrix=cm,
    display_labels=["Legitimate", "Fraud"]
).plot()

plt.title("Confusion Matrix")
plt.show()

results = pd.DataFrame(X_test, columns=[
    f"Feature_{i}" for i in range(X_test.shape[1])
])

results["Actual"] = y_test
results["Predicted"] = predictions
results["Fraud_Probability"] = probabilities
results["Correct"] = results["Actual"] == results["Predicted"]

errors = results[~results["Correct"]].copy()

print("\nMisclassified Samples:")
print(errors.head(10))

errors["Confidence"] = np.where(
    errors["Predicted"] == 1,
    errors["Fraud_Probability"],
    1 - errors["Fraud_Probability"]
)

print("\nMost Confident Incorrect Predictions:")
print(errors.sort_values("Confidence", ascending=False).head(10))

results["Confidence"] = np.where(
    results["Predicted"] == 1,
    results["Fraud_Probability"],
    1 - results["Fraud_Probability"]
)

plt.figure(figsize=(9, 5))
plt.hist(
    errors["Confidence"],
    bins=15,
    edgecolor="black"
)
plt.xlabel("Prediction Confidence")
plt.ylabel("Number of Errors")
plt.title("Confidence Distribution of Incorrect Predictions")
plt.show()

results["Probability_Group"] = pd.cut(
    results["Fraud_Probability"],
    bins=[0, 0.25, 0.50, 0.75, 1.0],
    include_lowest=True
)

print("\nAccuracy by Probability Group:")
print(results.groupby(
    "Probability_Group",
    observed=True
)["Correct"].mean())

# Regression residual analysis
from sklearn.datasets import make_regression
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error

X_reg, y_reg = make_regression(
    n_samples=1000,
    n_features=5,
    noise=25,
    random_state=42
)

X_train_reg, X_test_reg, y_train_reg, y_test_reg = train_test_split(
    X_reg, y_reg, test_size=0.2, random_state=42
)

reg_model = LinearRegression()
reg_model.fit(X_train_reg, y_train_reg)

reg_predictions = reg_model.predict(X_test_reg)
residuals = y_test_reg - reg_predictions

print("\nRegression MAE:", mean_absolute_error(
    y_test_reg, reg_predictions
))
print("Mean Residual:", residuals.mean())

plt.figure(figsize=(9, 5))
plt.scatter(reg_predictions, residuals, alpha=0.6)
plt.axhline(y=0, linestyle="--")
plt.xlabel("Predicted Values")
plt.ylabel("Residuals")
plt.title("Regression Residual Analysis")
plt.show()
