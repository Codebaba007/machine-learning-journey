
import matplotlib.pyplot as plt
import numpy as np

from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    roc_curve,
    roc_auc_score,
    precision_recall_curve,
    average_precision_score
)

X, y = make_classification(
    n_samples=2000,
    n_features=10,
    n_informative=6,
    n_redundant=2,
    weights=[0.80, 0.20],
    random_state=42
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42, stratify=y
)

model = make_pipeline(
    StandardScaler(),
    LogisticRegression(max_iter=1000)
)

model.fit(X_train, y_train)

probabilities = model.predict_proba(X_test)[:, 1]

# ROC Curve
fpr, tpr, roc_thresholds = roc_curve(y_test, probabilities)
roc_auc = roc_auc_score(y_test, probabilities)

print("ROC-AUC:", round(roc_auc, 3))

plt.figure(figsize=(7, 5))
plt.plot(fpr, tpr, label=f"ROC-AUC = {roc_auc:.3f}")
plt.plot([0, 1], [0, 1], linestyle="--", label="Random Classifier")
plt.xlabel("False Positive Rate")
plt.ylabel("True Positive Rate")
plt.title("ROC Curve")
plt.legend()
plt.grid()
plt.show()

# Precision-Recall Curve
precision, recall, pr_thresholds = precision_recall_curve(
    y_test, probabilities
)

average_precision = average_precision_score(y_test, probabilities)

print("Average Precision:", round(average_precision, 3))

plt.figure(figsize=(7, 5))
plt.plot(recall, precision, label=f"Average Precision = {average_precision:.3f}")
plt.xlabel("Recall")
plt.ylabel("Precision")
plt.title("Precision-Recall Curve")
plt.legend()
plt.grid()
plt.show()

# Inspect some threshold values
print("\nROC THRESHOLDS")
for i in range(0, len(roc_thresholds), max(1, len(roc_thresholds) // 5)):
    print(
        f"Threshold: {roc_thresholds[i]:.3f} | "
        f"FPR: {fpr[i]:.3f} | TPR: {tpr[i]:.3f}"
    )

print("\nPR THRESHOLDS")
for i in range(0, len(pr_thresholds), max(1, len(pr_thresholds) // 5)):
    print(
        f"Threshold: {pr_thresholds[i]:.3f} | "
        f"Precision: {precision[i]:.3f} | "
        f"Recall: {recall[i]:.3f}"
    )
