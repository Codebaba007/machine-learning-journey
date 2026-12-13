
import matplotlib.pyplot as plt

from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    roc_curve,
    roc_auc_score,
    precision_recall_curve,
    average_precision_score
)

X, y = make_classification(
    n_samples=2500,
    n_features=12,
    n_informative=7,
    n_redundant=3,
    weights=[0.85, 0.15],
    random_state=42
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42, stratify=y
)

models = {
    "Logistic Regression": make_pipeline(
        StandardScaler(),
        LogisticRegression(max_iter=1000)
    ),
    "Random Forest": RandomForestClassifier(
        n_estimators=150,
        random_state=42,
        class_weight="balanced"
    )
}

results = {}

for name, model in models.items():
    model.fit(X_train, y_train)

    probabilities = model.predict_proba(X_test)[:, 1]

    fpr, tpr, _ = roc_curve(y_test, probabilities)
    precision, recall, _ = precision_recall_curve(y_test, probabilities)

    roc_auc = roc_auc_score(y_test, probabilities)
    avg_precision = average_precision_score(y_test, probabilities)

    results[name] = {
        "fpr": fpr,
        "tpr": tpr,
        "precision": precision,
        "recall": recall,
        "roc_auc": roc_auc,
        "average_precision": avg_precision
    }

    print(f"\n{name}")
    print("ROC-AUC:", round(roc_auc, 3))
    print("Average Precision:", round(avg_precision, 3))

# Compare ROC curves
plt.figure(figsize=(8, 5))

for name, result in results.items():
    plt.plot(
        result["fpr"],
        result["tpr"],
        label=f"{name} (AUC={result['roc_auc']:.3f})"
    )

plt.plot([0, 1], [0, 1], linestyle="--", label="Random Classifier")
plt.xlabel("False Positive Rate")
plt.ylabel("True Positive Rate")
plt.title("ROC Curve Comparison")
plt.legend()
plt.grid()
plt.show()

# Compare Precision-Recall curves
plt.figure(figsize=(8, 5))

for name, result in results.items():
    plt.plot(
        result["recall"],
        result["precision"],
        label=f"{name} (AP={result['average_precision']:.3f})"
    )

plt.xlabel("Recall")
plt.ylabel("Precision")
plt.title("Precision-Recall Curve Comparison")
plt.legend()
plt.grid()
plt.show()

best_roc = max(results, key=lambda name: results[name]["roc_auc"])
best_ap = max(results, key=lambda name: results[name]["average_precision"])

print("\nBest ROC-AUC:", best_roc)
print("Best Average Precision:", best_ap)
