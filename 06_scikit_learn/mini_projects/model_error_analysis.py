
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.datasets import make_classification, make_regression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    ConfusionMatrixDisplay,
    mean_absolute_error,
    mean_squared_error
)

X, y = make_classification(
    n_samples=5000,
    n_features=12,
    n_informative=8,
    n_redundant=2,
    weights=[0.90, 0.10],
    flip_y=0.02,
    random_state=42
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

models = {
    "Logistic Regression": make_pipeline(
        StandardScaler(),
        LogisticRegression(
            max_iter=1000,
            class_weight="balanced"
        )
    ),
    "Random Forest": RandomForestClassifier(
        n_estimators=200,
        max_depth=10,
        class_weight="balanced",
        random_state=42
    ),
    "Gradient Boosting": GradientBoostingClassifier(
        n_estimators=150,
        learning_rate=0.05,
        max_depth=3,
        random_state=42
    )
}

comparison = []
error_data = {}

for name, model in models.items():
    model.fit(X_train, y_train)

    predictions = model.predict(X_test)
    probabilities = model.predict_proba(X_test)[:, 1]

    tn, fp, fn, tp = confusion_matrix(
        y_test, predictions
    ).ravel()

    comparison.append({
        "Model": name,
        "Accuracy": accuracy_score(y_test, predictions),
        "Precision": precision_score(
            y_test, predictions, zero_division=0
        ),
        "Recall": recall_score(
            y_test, predictions, zero_division=0
        ),
        "F1": f1_score(
            y_test, predictions, zero_division=0
        ),
        "False Positives": fp,
        "False Negatives": fn
    })

    error_data[name] = {
        "predictions": predictions,
        "probabilities": probabilities,
        "model": model
    }

comparison_df = pd.DataFrame(comparison)

print("Model Comparison:")
print(comparison_df.sort_values(
    "F1", ascending=False
).to_string(index=False))

best_name = comparison_df.loc[
    comparison_df["F1"].idxmax(), "Model"
]

best = error_data[best_name]
best_predictions = best["predictions"]
best_probabilities = best["probabilities"]

print("\nSelected Model:", best_name)

cm = confusion_matrix(y_test, best_predictions)

ConfusionMatrixDisplay(
    confusion_matrix=cm,
    display_labels=["Legitimate", "Fraud"]
).plot()

plt.title(f"Confusion Matrix: {best_name}")
plt.show()

results = pd.DataFrame(
    X_test,
    columns=[f"Feature_{i}" for i in range(X_test.shape[1])]
)

results["Actual"] = y_test
results["Predicted"] = best_predictions
results["Probability"] = best_probabilities
results["Correct"] = results["Actual"] == results["Predicted"]

results["Confidence"] = np.where(
    results["Predicted"] == 1,
    results["Probability"],
    1 - results["Probability"]
)

errors = results[~results["Correct"]].copy()

print("\nTotal Errors:", len(errors))
print("\nMisclassified Samples:")
print(errors.head(15))

print("\nMost Confident Incorrect Predictions:")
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
    Errors=("Correct", lambda x: (~x).sum())
)

print("\nGroup-Level Error Analysis:")
print(group_analysis)

group_analysis["Accuracy"].plot(
    kind="bar",
    figsize=(9, 5)
)

plt.title("Accuracy Across Feature Groups")
plt.xlabel("Feature 0 Group")
plt.ylabel("Accuracy")
plt.ylim(0, 1)
plt.tight_layout()
plt.show()

plt.figure(figsize=(9, 5))
plt.hist(
    errors["Confidence"],
    bins=15,
    edgecolor="black"
)
plt.xlabel("Prediction Confidence")
plt.ylabel("Number of Errors")
plt.title("Confidence of Incorrect Predictions")
plt.tight_layout()
plt.show()

# Regression residual analysis
X_reg, y_reg = make_regression(
    n_samples=1500,
    n_features=6,
    noise=35,
    random_state=42
)

X_train_reg, X_test_reg, y_train_reg, y_test_reg = train_test_split(
    X_reg, y_reg, test_size=0.2, random_state=42
)

reg_model = LinearRegression()
reg_model.fit(X_train_reg, y_train_reg)

reg_predictions = reg_model.predict(X_test_reg)
residuals = y_test_reg - reg_predictions

print("\nRegression Analysis")
print("MAE:", mean_absolute_error(y_test_reg, reg_predictions))
print("RMSE:", np.sqrt(mean_squared_error(
    y_test_reg, reg_predictions
)))

plt.figure(figsize=(9, 5))
plt.scatter(reg_predictions, residuals, alpha=0.6)
plt.axhline(y=0, linestyle="--")
plt.xlabel("Predicted Values")
plt.ylabel("Residuals")
plt.title("Regression Residual Analysis")
plt.tight_layout()
plt.show()

reg_results = pd.DataFrame({
    "Actual": y_test_reg,
    "Predicted": reg_predictions,
    "Residual": residuals,
    "Absolute_Error": np.abs(residuals)
})

print("\nLargest Regression Errors:")
print(reg_results.nlargest(10, "Absolute_Error"))
