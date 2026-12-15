
import numpy as np
import matplotlib.pyplot as plt
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, accuracy_score

X, y = make_classification(
    n_samples=3000,
    n_features=12,
    n_informative=8,
    n_redundant=2,
    weights=[0.90, 0.10],
    random_state=42
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

model = make_pipeline(
    StandardScaler(),
    LogisticRegression(max_iter=1000)
)

model.fit(X_train, y_train)

probabilities = model.predict_proba(X_test)[:, 1]

FP_COST = 100
FN_COST = 5000

def evaluate_cost(y_true, probabilities, threshold):
    predictions = (probabilities >= threshold).astype(int)

    tn, fp, fn, tp = confusion_matrix(
        y_true, predictions, labels=[0, 1]
    ).ravel()

    total_cost = fp * FP_COST + fn * FN_COST

    return {
        "threshold": threshold,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "tp": tp,
        "accuracy": accuracy_score(y_true, predictions),
        "total_cost": total_cost,
        "average_cost": total_cost / len(y_true)
    }

thresholds = np.arange(0.01, 0.51, 0.01)
results = [
    evaluate_cost(y_test, probabilities, t)
    for t in thresholds
]

best = min(results, key=lambda result: result["total_cost"])

print("Default Threshold:", 0.50)
print("Best Threshold:", round(best["threshold"], 2))
print("Best Total Cost:", best["total_cost"])
print("Best Average Cost:", round(best["average_cost"], 2))
print("Best Confusion Matrix Counts:")
print(best)

print("\nThreshold Comparison")

for result in results[::5]:
    print(
        f"Threshold: {result['threshold']:.2f} | "
        f"Cost: {result['total_cost']} | "
        f"Accuracy: {result['accuracy']:.3f}"
    )

plt.figure(figsize=(9, 5))
plt.plot(
    thresholds,
    [r["total_cost"] for r in results],
    label="Total Cost"
)
plt.axvline(
    best["threshold"],
    linestyle="--",
    label="Best Threshold"
)
plt.xlabel("Classification Threshold")
plt.ylabel("Total Cost")
plt.title("Cost vs Classification Threshold")
plt.legend()
plt.grid()
plt.show()
