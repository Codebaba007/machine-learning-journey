
import numpy as np

from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

X, y = make_classification(
    n_samples=3000,
    n_features=12,
    n_informative=7,
    n_redundant=3,
    weights=[0.82, 0.18],
    class_sep=0.9,
    random_state=42
)

print("CUSTOMER CHURN THRESHOLD ANALYSIS")
print("=" * 50)
print("Dataset:", X.shape)
print("Non-churn:", np.sum(y == 0))
print("Churn:", np.sum(y == 1))

# Split data into training, validation, and testing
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

# Compare thresholds using validation data
print("\nVALIDATION THRESHOLD COMPARISON")
print("-" * 65)

print(f"{'Threshold':<12}{'Precision':<14}{'Recall':<14}{'F1':<14}")

for threshold in np.arange(0.10, 0.91, 0.10):
    predictions = (val_probabilities >= threshold).astype(int)

    precision = precision_score(y_val, predictions, zero_division=0)
    recall = recall_score(y_val, predictions, zero_division=0)
    f1 = f1_score(y_val, predictions, zero_division=0)

    print(
        f"{threshold:<12.2f}"
        f"{precision:<14.3f}"
        f"{recall:<14.3f}"
        f"{f1:<14.3f}"
    )

# Select threshold with the highest validation F1
best_threshold = 0.5
best_validation_f1 = -1

for threshold in np.arange(0.10, 0.91, 0.01):
    predictions = (val_probabilities >= threshold).astype(int)
    score = f1_score(y_val, predictions, zero_division=0)

    if score > best_validation_f1:
        best_validation_f1 = score
        best_threshold = threshold

print("\nSELECTED THRESHOLD")
print("Threshold:", round(best_threshold, 2))
print("Validation F1:", round(best_validation_f1, 3))

# Compare default and tuned thresholds on test data
test_probabilities = model.predict_proba(X_test)[:, 1]

default_predictions = (test_probabilities >= 0.5).astype(int)
tuned_predictions = (test_probabilities >= best_threshold).astype(int)


def evaluate_model(y_true, predictions, title):
    print(f"\n{title}")
    print("-" * 45)

    print("Accuracy:", round(accuracy_score(y_true, predictions), 3))
    print("Balanced accuracy:", round(balanced_accuracy_score(y_true, predictions), 3))
    print("Precision:", round(precision_score(y_true, predictions, zero_division=0), 3))
    print("Recall:", round(recall_score(y_true, predictions, zero_division=0), 3))
    print("F1:", round(f1_score(y_true, predictions, zero_division=0), 3))

    print("\nConfusion matrix:")
    print(confusion_matrix(y_true, predictions))


evaluate_model(y_test, default_predictions, "DEFAULT THRESHOLD: 0.50")

evaluate_model(
    y_test,
    tuned_predictions,
    f"TUNED THRESHOLD: {best_threshold:.2f}"
)

print("\nCLASSIFICATION REPORT")
print(
    classification_report(
        y_test,
        tuned_predictions,
        target_names=["No Churn", "Churn"],
        zero_division=0
    )
)
