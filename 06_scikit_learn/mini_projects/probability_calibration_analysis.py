
import matplotlib.pyplot as plt
import pandas as pd

from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.calibration import CalibratedClassifierCV, CalibrationDisplay
from sklearn.metrics import (
    brier_score_loss,
    log_loss,
    roc_auc_score,
    precision_score,
    recall_score,
    f1_score
)

X, y = make_classification(
    n_samples=5000,
    n_features=15,
    n_informative=8,
    n_redundant=4,
    weights=[0.90, 0.10],
    class_sep=0.8,
    random_state=42
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, stratify=y, random_state=42
)

base_model = RandomForestClassifier(
    n_estimators=200,
    max_depth=8,
    min_samples_leaf=5,
    class_weight="balanced",
    random_state=42
)

models = {
    "Uncalibrated": base_model,
    "Sigmoid": CalibratedClassifierCV(
        estimator=base_model,
        method="sigmoid",
        cv=5
    ),
    "Isotonic": CalibratedClassifierCV(
        estimator=base_model,
        method="isotonic",
        cv=5
    )
}

results = {}

for name, model in models.items():
    model.fit(X_train, y_train)

    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)

    results[name] = {
        "probabilities": probabilities,
        "predictions": predictions,
        "brier": brier_score_loss(y_test, probabilities),
        "log_loss": log_loss(y_test, probabilities),
        "roc_auc": roc_auc_score(y_test, probabilities),
        "precision": precision_score(y_test, predictions, zero_division=0),
        "recall": recall_score(y_test, predictions, zero_division=0),
        "f1": f1_score(y_test, predictions, zero_division=0)
    }

# Calibration curves
fig, ax = plt.subplots(figsize=(8, 6))

for name, result in results.items():
    CalibrationDisplay.from_predictions(
        y_test,
        result["probabilities"],
        n_bins=10,
        name=name,
        ax=ax
    )

ax.set_title("Random Forest Probability Calibration")
ax.grid()
plt.show()

# Probability distribution
plt.figure(figsize=(8, 5))

for name, result in results.items():
    plt.hist(
        result["probabilities"],
        bins=25,
        alpha=0.4,
        label=name
    )

plt.xlabel("Predicted Probability")
plt.ylabel("Number of Predictions")
plt.title("Probability Distribution Comparison")
plt.legend()
plt.grid()
plt.show()

# Performance comparison
comparison = []

for name, result in results.items():
    comparison.append({
        "Model": name,
        "Brier Score": result["brier"],
        "Log Loss": result["log_loss"],
        "ROC-AUC": result["roc_auc"],
        "Precision": result["precision"],
        "Recall": result["recall"],
        "F1": result["f1"]
    })

comparison_df = pd.DataFrame(comparison)

print("\nMODEL COMPARISON")
print(comparison_df.round(4).to_string(index=False))

best_calibrated = min(
    results,
    key=lambda name: results[name]["brier"]
)

print("\nBest model by Brier Score:", best_calibrated)

print("\nPROJECT CONCLUSION")
print("Calibration changes predicted probability estimates.")
print("It does not guarantee improved ROC-AUC or classification accuracy.")
print("Compare calibration curves and probability metrics before choosing.")
