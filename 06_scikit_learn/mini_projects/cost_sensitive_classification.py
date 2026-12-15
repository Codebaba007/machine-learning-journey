
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import confusion_matrix, accuracy_score, precision_score, recall_score, f1_score

X, y = make_classification(
    n_samples=6000,
    n_features=15,
    n_informative=10,
    n_redundant=3,
    weights=[0.90, 0.10],
    flip_y=0.01,
    random_state=42
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

models = {
    "Logistic Regression": make_pipeline(
        StandardScaler(),
        LogisticRegression(max_iter=1000)
    ),
    "Random Forest": RandomForestClassifier(
        n_estimators=200,
        max_depth=10,
        min_samples_leaf=3,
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

FP_COST = 100
FN_COST = 5000

thresholds = np.arange(0.01, 0.51, 0.01)
results = []
cost_curves = {}

for name, model in models.items():
    model.fit(X_train, y_train)
    probabilities = model.predict_proba(X_test)[:, 1]

    model_costs = []

    for threshold in thresholds:
        predictions = (probabilities >= threshold).astype(int)

        tn, fp, fn, tp = confusion_matrix(
            y_test, predictions, labels=[0, 1]
        ).ravel()

        total_cost = fp * FP_COST + fn * FN_COST

        results.append({
            "Model": name,
            "Threshold": threshold,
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
            "False Negatives": fn,
            "Total Cost": total_cost,
            "Average Cost": total_cost / len(y_test)
        })

        model_costs.append(total_cost)

    cost_curves[name] = model_costs

results_df = pd.DataFrame(results)

best_result = results_df.loc[
    results_df["Total Cost"].idxmin()
]

print("Best Model Configuration:")
print(best_result.to_string())

print("\nBest Configuration Per Model:")

for name in models:
    model_results = results_df[
        results_df["Model"] == name
    ]

    best = model_results.loc[
        model_results["Total Cost"].idxmin()
    ]

    print(
        f"{name}: Threshold={best['Threshold']:.2f}, "
        f"Cost={best['Total Cost']}"
    )

plt.figure(figsize=(10, 6))

for name, costs in cost_curves.items():
    plt.plot(thresholds, costs, label=name)

plt.xlabel("Classification Threshold")
plt.ylabel("Total Business Cost")
plt.title("Cost Comparison Across Classification Thresholds")
plt.legend()
plt.grid()
plt.show()

plt.figure(figsize=(10, 6))

for name, model_costs in cost_curves.items():
    plt.plot(thresholds, model_costs, label=name)

plt.axvline(
    best_result["Threshold"],
    linestyle="--",
    label="Overall Best Threshold"
)

plt.xlabel("Classification Threshold")
plt.ylabel("Total Cost")
plt.title("Best Cost-Sensitive Classification Configuration")
plt.legend()
plt.grid()
plt.show()
