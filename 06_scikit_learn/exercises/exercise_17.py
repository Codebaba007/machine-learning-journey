
import numpy as np

from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

X, y = make_classification(
    n_samples=2000,
    n_features=10,
    n_informative=6,
    n_redundant=2,
    weights=[0.80, 0.20],
    random_state=42
)

# 60% training, 20% validation, 20% testing
X_train_val, X_test, y_train_val, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42, stratify=y
)

X_train, X_val, y_train, y_val = train_test_split(
    X_train_val, y_train_val, test_size=0.25,
    random_state=42, stratify=y_train_val
)

model = make_pipeline(
    StandardScaler(),
    LogisticRegression(max_iter=1000)
)

model.fit(X_train, y_train)

val_probabilities = model.predict_proba(X_val)[:, 1]

# Compare thresholds on validation data
print("THRESHOLD COMPARISON")
print("-" * 65)

for threshold in [0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]:
    predictions = (val_probabilities >= threshold).astype(int)

    precision = precision_score(y_val, predictions, zero_division=0)
    recall = recall_score(y_val, predictions, zero_division=0)
    f1 = f1_score(y_val, predictions, zero_division=0)

    print(
        f"Threshold: {threshold:.2f} | "
        f"Precision: {precision:.3f} | "
        f"Recall: {recall:.3f} | "
        f"F1: {f1:.3f}"
    )

# Find the best validation F1 threshold
best_threshold = 0.5
best_f1 = -1

for threshold in np.arange(0.10, 0.91, 0.01):
    predictions = (val_probabilities >= threshold).astype(int)
    score = f1_score(y_val, predictions, zero_division=0)

    if score > best_f1:
        best_f1 = score
        best_threshold = threshold

# Evaluate on test data
test_probabilities = model.predict_proba(X_test)[:, 1]

default_predictions = (test_probabilities >= 0.5).astype(int)
tuned_predictions = (test_probabilities >= best_threshold).astype(int)

print("\nSELECTED THRESHOLD:", round(best_threshold, 2))
print("VALIDATION F1:", round(best_f1, 3))

print("\nDEFAULT THRESHOLD TEST RESULTS")
print("Precision:", precision_score(y_test, default_predictions, zero_division=0))
print("Recall:", recall_score(y_test, default_predictions, zero_division=0))
print("F1:", f1_score(y_test, default_predictions, zero_division=0))

print("\nTUNED THRESHOLD TEST RESULTS")
print("Precision:", precision_score(y_test, tuned_predictions, zero_division=0))
print("Recall:", recall_score(y_test, tuned_predictions, zero_division=0))
print("F1:", f1_score(y_test, tuned_predictions, zero_division=0))

print("\nCONFUSION MATRIX")
print(confusion_matrix(y_test, tuned_predictions))
