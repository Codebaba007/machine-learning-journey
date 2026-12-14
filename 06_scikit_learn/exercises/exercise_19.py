
import matplotlib.pyplot as plt

from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import CalibratedClassifierCV, CalibrationDisplay
from sklearn.metrics import (
    brier_score_loss,
    log_loss,
    roc_auc_score
)

X, y = make_classification(
    n_samples=3000,
    n_features=12,
    n_informative=7,
    n_redundant=3,
    weights=[0.85, 0.15],
    class_sep=0.9,
    random_state=42
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, stratify=y, random_state=42
)

base_model = make_pipeline(
    StandardScaler(),
    LogisticRegression(max_iter=1000)
)

sigmoid_model = CalibratedClassifierCV(
    estimator=base_model,
    method="sigmoid",
    cv=5
)

isotonic_model = CalibratedClassifierCV(
    estimator=base_model,
    method="isotonic",
    cv=5
)

models = {
    "Uncalibrated": base_model,
    "Sigmoid": sigmoid_model,
    "Isotonic": isotonic_model
}

results = {}

for name, model in models.items():
    model.fit(X_train, y_train)

    probabilities = model.predict_proba(X_test)[:, 1]

    results[name] = probabilities

    print(f"\n{name}")
    print("-" * 35)
    print("Brier Score:", round(brier_score_loss(y_test, probabilities), 4))
    print("Log Loss:", round(log_loss(y_test, probabilities), 4))
    print("ROC-AUC:", round(roc_auc_score(y_test, probabilities), 4))

# Compare calibration curves
fig, ax = plt.subplots(figsize=(8, 6))

for name, probabilities in results.items():
    CalibrationDisplay.from_predictions(
        y_test,
        probabilities,
        n_bins=10,
        name=name,
        ax=ax
    )

ax.set_title("Calibration Comparison")
ax.grid()
plt.show()

# Compare metrics
print("\nMODEL COMPARISON")
print("-" * 65)
print(f"{'Model':<18}{'Brier Score':<16}{'Log Loss':<15}{'ROC-AUC':<12}")

for name, probabilities in results.items():
    print(
        f"{name:<18}"
        f"{brier_score_loss(y_test, probabilities):<16.4f}"
        f"{log_loss(y_test, probabilities):<15.4f}"
        f"{roc_auc_score(y_test, probabilities):<12.4f}"
    )
