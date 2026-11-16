"""
Day 16: Model Persistence and Saving Trained Models

Topics covered:
1. Why model persistence matters (separating training from inference)
2. Saving and loading trained models with joblib
3. Verifying identical predictions before and after loading
4. Saving complete preprocessing + model pipelines (avoiding preprocessing mismatch)
5. Saving model metadata alongside the trained pipeline
6. Compression, version checks, and cleanup best practices
"""

import datetime
import os
import tempfile
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.datasets import make_classification
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def demo_basic_model_persistence(artifact_dir: str) -> None:
    """Demonstrates saving and loading a standalone Scikit-learn model."""
    print("=== 1. Basic Model Persistence with joblib ===")

    X, y = make_classification(
        n_samples=600,
        n_features=8,
        n_informative=5,
        random_state=42,
    )

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Train model
    model = LogisticRegression(random_state=42)
    model.fit(X_train, y_train)

    original_preds = model.predict(X_test)
    original_probs = model.predict_proba(X_test)

    # Save trained model to disk
    model_path = os.path.join(artifact_dir, "basic_logistic_model.joblib")
    joblib.dump(model, model_path)
    print(f"Saved model to: {model_path}")
    print(f"File size: {os.path.getsize(model_path):,} bytes")

    # Load model back from disk without retraining
    loaded_model = joblib.load(model_path)

    loaded_preds = loaded_model.predict(X_test)
    loaded_probs = loaded_model.predict_proba(X_test)

    print("Predictions identical:", np.array_equal(original_preds, loaded_preds))
    print("Probabilities identical:", np.allclose(original_probs, loaded_probs))
    print()


def demo_pipeline_persistence_and_metadata(artifact_dir: str) -> None:
    """
    Demonstrates why saving the entire preprocessing + estimator Pipeline
    is essential, and how to bundle metadata safely.
    """
    print("=== 2. Full Pipeline Persistence + Metadata Bundle ===")

    # Simulated customer dataset with numeric missing values and categories
    rng = np.random.default_rng(42)
    n_samples = 400

    age = rng.integers(20, 65, size=n_samples).astype(float)
    monthly_spend = rng.normal(120, 45, size=n_samples).clip(20, 350)
    support_tickets = rng.integers(0, 7, size=n_samples)
    contract_type = rng.choice(["Month-to-Month", "One-Year", "Two-Year"], size=n_samples)

    # Inject missing values realistically
    age[rng.choice(n_samples, size=25, replace=False)] = np.nan
    monthly_spend[rng.choice(n_samples, size=20, replace=False)] = np.nan

    # Generate synthetic target with realistic signal
    logit = (
        0.45 * support_tickets
        - 0.015 * np.nan_to_num(monthly_spend, nan=120.0)
        + np.where(contract_type == "Month-to-Month", 1.1, -0.8)
        - 0.5
    )
    prob_churn = 1 / (1 + np.exp(-logit))
    churn = (rng.random(n_samples) < prob_churn).astype(int)

    df = pd.DataFrame({
        "age": age,
        "monthly_spend": monthly_spend,
        "support_tickets": support_tickets,
        "contract_type": contract_type,
    })

    X_train, X_test, y_train, y_test = train_test_split(
        df, churn, test_size=0.2, random_state=42, stratify=churn
    )

    numeric_features = ["age", "monthly_spend", "support_tickets"]
    categorical_features = ["contract_type"]

    numeric_transformer = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])

    categorical_transformer = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore")),
    ])

    preprocessor = ColumnTransformer(transformers=[
        ("num", numeric_transformer, numeric_features),
        ("cat", categorical_transformer, categorical_features),
    ])

    # Fit preprocessing + model strictly on X_train inside a single Pipeline
    full_pipeline = Pipeline(steps=[
        ("preprocessor", preprocessor),
        ("classifier", LogisticRegression(max_iter=1000, random_state=42)),
    ])

    full_pipeline.fit(X_train, y_train)

    y_pred = full_pipeline.predict(X_test)
    acc = accuracy_score(y_test, y_pred)
    bal_acc = balanced_accuracy_score(y_test, y_pred)
    f1 = f1_score(y_test, y_pred)

    # Bundle model + metadata in one dictionary
    artifact = {
        "pipeline": full_pipeline,
        "feature_names": list(X_train.columns),
        "target_name": "churn",
        "metrics": {
            "accuracy": round(float(acc), 4),
            "balanced_accuracy": round(float(bal_acc), 4),
            "f1_score": round(float(f1), 4),
        },
        "sklearn_version": sklearn.__version__,
        "saved_at": datetime.datetime.now().isoformat(),
    }

    uncompressed_path = os.path.join(artifact_dir, "churn_pipeline_raw.joblib")
    compressed_path = os.path.join(artifact_dir, "churn_pipeline_compressed.joblib")

    joblib.dump(artifact, uncompressed_path, compress=0)
    joblib.dump(artifact, compressed_path, compress=3)

    print(f"Uncompressed size: {os.path.getsize(uncompressed_path):,} bytes")
    print(f"Compressed (level 3) size: {os.path.getsize(compressed_path):,} bytes")

    # Simulate loading in a separate inference script
    loaded_artifact = joblib.load(compressed_path)
    loaded_pipeline = loaded_artifact["pipeline"]

    print("\nLoaded Artifact Metadata:")
    print(f"  Scikit-learn version: {loaded_artifact['sklearn_version']}")
    print(f"  Saved at:             {loaded_artifact['saved_at']}")
    print(f"  Expected features:    {loaded_artifact['feature_names']}")
    print(f"  Test Accuracy:        {loaded_artifact['metrics']['accuracy'] * 100:.2f}%")
    print(f"  Test Balanced Acc:    {loaded_artifact['metrics']['balanced_accuracy'] * 100:.2f}%")
    print(f"  Test F1-score:        {loaded_artifact['metrics']['f1_score'] * 100:.2f}%")

    # Predict directly on raw, unseen rows containing missing values
    unseen_customers = pd.DataFrame({
        "age": [np.nan, 48.0],
        "monthly_spend": [55.0, np.nan],
        "support_tickets": [5, 0],
        "contract_type": ["Month-to-Month", "Two-Year"],
    })

    preds = loaded_pipeline.predict(unseen_customers)
    probs = loaded_pipeline.predict_proba(unseen_customers)[:, 1]

    print("\nInference on Unseen Raw Customers:")
    for idx, (pred, prob) in enumerate(zip(preds, probs), start=1):
        print(f"  Customer {idx}: Predicted Churn = {pred} (Probability = {prob * 100:.2f}%)")


if __name__ == "__main__":
    # Use a temporary directory so running notes leaves the repo clean
    with tempfile.TemporaryDirectory() as tmp_dir:
        demo_basic_model_persistence(tmp_dir)
        demo_pipeline_persistence_and_metadata(tmp_dir)