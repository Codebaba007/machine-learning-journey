
import pandas as pd

from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.metrics import accuracy_score, f1_score, classification_report

X, y = make_classification(
    n_samples=2500,
    n_features=12,
    n_informative=8,
    n_redundant=2,
    weights=[0.85, 0.15],
    random_state=42
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

models = {
    "Logistic Regression": make_pipeline(
        StandardScaler(),
        LogisticRegression(max_iter=1000, class_weight="balanced")
    ),
    "Random Forest": RandomForestClassifier(
        n_estimators=150,
        class_weight="balanced",
        random_state=42
    ),
    "Gradient Boosting": GradientBoostingClassifier(
        n_estimators=100,
        random_state=42
    )
}

results = []

for name, model in models.items():
    scores = cross_val_score(
        model,
        X_train,
        y_train,
        cv=5,
        scoring="f1",
        n_jobs=-1
    )

    results.append({
        "Model": name,
        "Mean F1": scores.mean(),
        "Std F1": scores.std()
    })

results_df = pd.DataFrame(results)

print("Cross-Validation Results:")
print(results_df.sort_values("Mean F1", ascending=False).to_string(index=False))

best_name = results_df.loc[results_df["Mean F1"].idxmax(), "Model"]
best_model = models[best_name]

best_model.fit(X_train, y_train)
predictions = best_model.predict(X_test)

print("\nSelected Model:", best_name)
print("Test Accuracy:", accuracy_score(y_test, predictions))
print("Test F1:", f1_score(y_test, predictions))
print("\nClassification Report:")
print(classification_report(y_test, predictions))
