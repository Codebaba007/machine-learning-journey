
import numpy as np
import pandas as pd
from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, accuracy_score

X, y = make_classification(
    n_samples=4000,
    n_features=15,
    n_informative=10,
    n_redundant=3,
    weights=[0.90, 0.10],
    random_state=42
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

models = {
    "Standard Logistic Regression": LogisticRegression(
        max_iter=1000
    ),
    "Balanced Logistic Regression": LogisticRegression(
        class_weight="balanced",
        max_iter=1000
    )
}

FP_COST = 100
FN_COST = 5000

results = []

for name, classifier in models.items():
    model = make_pipeline(
        StandardScaler(),
        classifier
    )

    model.fit(X_train, y_train)

    probabilities = model.predict_proba(X_test)[:, 1]

    for threshold in [0.05, 0.10, 0.20, 0.50]:
        predictions = (probabilities >= threshold).astype(int)

        tn, fp, fn, tp = confusion_matrix(
            y_test, predictions, labels=[0, 1]
        ).ravel()

        total_cost = fp * FP_COST + fn * FN_COST

        results.append({
            "Model": name,
            "Threshold": threshold,
            "Accuracy": accuracy_score(y_test, predictions),
            "False Positives": fp,
            "False Negatives": fn,
            "Total Cost": total_cost,
            "Average Cost": total_cost / len(y_test)
        })

results_df = pd.DataFrame(results)

print(results_df.to_string(index=False))

best_result = results_df.loc[results_df["Total Cost"].idxmin()]

print("\nBest Configuration:")
print(best_result)
