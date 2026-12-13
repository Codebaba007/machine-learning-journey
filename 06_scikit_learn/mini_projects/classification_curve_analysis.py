
import matplotlib.pyplot as plt
import numpy as np

from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import (
    roc_curve,
    roc_auc_score,
    precision_recall_curve,
    average_precision_score,
    confusion_matrix,
    classification_report
)

X, y = make_classification(
    n_samples=5000,
    n_features=15,
    n_informative=8,
    n_redundant=4,
    n_clusters_per_class=2,
    weights=[0.90, 0.10],
    class_sep=0.9,
    random_state=42
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42, stratify=y
)

print("IMBALANCED CLASSIFICATION ANALYSIS")
print("=" * 55)
print("Dataset shape:", X.shape)
print("Negative cases:", np.sum(y == 0))
print("Positive cases:", np.sum(y == 1))
print("Positive class percentage:", round(np.mean(y) * 100, 2), "%")

models = {
    "Logistic Regression": make_pipeline(
        StandardScaler(),
        LogisticRegression(max_iter=1000)
    ),
    "Random Forest": RandomForestClassifier(
        n_estimators=200,
        class_weight="balanced",
        random_state=42
    ),
    "Gradient Boosting": GradientBoostingClassifier(
        n_estimators=100,
        learning_rate=0.1,
        random_state=42
    )
}

results = {}

for name, model in models.items():
    model.fit(X_train, y_train)

    probabilities = model.predict_proba(X_test)[:, 1]
    predictions = (probabilities >= 0.5).astype(int)

    fpr, tpr, _ = roc_curve(y_test, probabilities)
    precision, recall, thresholds = precision_recall_curve(
        y_test, probabilities
    )

    roc_auc = roc_auc_score(y_test, probabilities)
    avg_precision = average_precision_score(y_test, probabilities)

    results[name] = {
        "probabilities": probabilities,
        "predictions": predictions,
        "fpr": fpr,
        "tpr": tpr,
        "precision": precision,
        "recall": recall,
        "thresholds": thresholds,
        "roc_auc": roc_auc,
        "average_precision": avg_precision
    }

    print(f"\n{name}")
    print("-" * 40)
    print("ROC-AUC:", round(roc_auc, 3))
    print("Average Precision:", round(avg_precision, 3))
    print("Confusion Matrix:")
    print(confusion_matrix(y_test, predictions))

# ROC curve comparison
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

# Precision-Recall curve comparison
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

# Compare model scores
print("\nMODEL COMPARISON")
print("-" * 65)
print(f"{'Model':<25}{'ROC-AUC':<15}{'Average Precision':<20}")

for name, result in results.items():
    print(
        f"{name:<25}"
        f"{result['roc_auc']:<15.3f}"
        f"{result['average_precision']:<20.3f}"
    )

best_model_name = max(
    results,
    key=lambda name: results[name]["average_precision"]
)

best_result = results[best_model_name]

print("\nBEST MODEL BY AVERAGE PRECISION:", best_model_name)
print("\nCLASSIFICATION REPORT AT DEFAULT THRESHOLD")

print(
    classification_report(
        y_test,
        best_result["predictions"],
        target_names=["Negative", "Positive"],
        zero_division=0
    )
)
