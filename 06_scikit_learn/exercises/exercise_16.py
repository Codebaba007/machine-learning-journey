"""
Day 16 Exercise (Solved): Model Persistence and Saving Trained Models

Tasks completed:
1. Build a synthetic dataset with numeric and categorical features plus missing values.
2. Split into training and testing sets before fitting any preprocessing step.
3. Build a single Pipeline combining ColumnTransformer and LogisticRegression.
4. Fit the pipeline strictly on X_train and evaluate on X_test.
5. Save an artifact bundle (pipeline + metadata + metrics) using joblib with compression.
6. Load the saved artifact from disk, verify version compatibility, verify identical
   predictions on X_test, and run inference on new unseen raw data.
"""

import datetime
import os
import tempfile
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def create_loan_dataset(n_samples: int = 500, random_state: int = 42) -> tuple[pd.DataFrame, np.ndarray]:
    """Creates a synthetic loan approval dataset with missing values."""
    rng = np.random.default_rng(random_state)

    annual_income = rng.normal(65000, 22000, size=n_samples).clip(18000, 180000)
    credit_score = rng.integers(500, 830, size=n_samples).astype(float)
    debt_to_income = rng.uniform(0.05, 0.65, size=n_samples)
    employment_status = rng.choice(["Full-Time", "Self-Employed", "Part-Time"], size=n_samples)

    # Introduce missing values
    annual_income[rng.choice(n_samples, size=30, replace=False)] = np.nan
    credit_score[rng.choice(n_samples, size=25, replace=False)] = np.nan
    employment_status = employment_status.astype(object)
    employment_status[rng.choice(n_samples, size=15, replace=False)] = None

    # Create target
    score = (
        0.00003 * np.nan_to_num(annual_income, nan=65000)
        + 0.015 * np.nan_to_num(credit_score, nan=660)
        - 4.2 * debt_to_income
        + np.where(employment_status == "Full-Time", 0.7, -0.3)
        - 9.5
    )
    probs = 1 / (1 + np.exp(-score))
    approved = (rng.random(n_samples) < probs).astype(int)

    X = pd.DataFrame({
        "annual_income": annual_income,
        "credit_score": credit_score,
        "debt_to_income": debt_to_income,
        "employment_status": employment_status,
    })
    return X, approved


def main() -> None:
    # Step 1: Load dataset and perform train/test split first
    X, y = create_loan_dataset(n_samples=500, random_state=42)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Step 2: Define preprocessing and full pipeline
    numeric_cols = ["annual_income", "credit_score", "debt_to_income"]
    categorical_cols = ["employment_status"]

    numeric_pipeline = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])

    categorical_pipeline = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore")),
    ])

    preprocessor = ColumnTransformer(transformers=[
        ("num", numeric_pipeline, numeric_cols),
        ("cat", categorical_pipeline, categorical_cols),
    ])

    model_pipeline = Pipeline(steps=[
        ("preprocessor", preprocessor),
        ("classifier", LogisticRegression(max_iter=1000, random_state=42)),
    ])

    # Step 3: Fit strictly on X_train
    model_pipeline.fit(X_train, y_train)

    # Step 4: Evaluate on X_test
    original_preds = model_pipeline.predict(X_test)
    acc = accuracy_score(y_test, original_preds)
    bal_acc = balanced_accuracy_score(y_test, original_preds)
    f1 = f1_score(y_test, original_preds)

    print("=== Original Pipeline Evaluation ===")
    print(f"Accuracy:          {acc * 100:.2f}%")
    print(f"Balanced Accuracy: {bal_acc * 100:.2f}%")
    print(f"F1-score:          {f1 * 100:.2f}%")

    # Step 5: Save pipeline + metadata bundle using joblib
    with tempfile.TemporaryDirectory() as tmp_dir:
        artifact_path = os.path.join(tmp_dir, "loan_approval_pipeline_v1.joblib")

        artifact = {
            "model": model_pipeline,
            "feature_names": list(X_train.columns),
            "target_name": "approved",
            "metrics": {
                "accuracy": float(acc),
                "balanced_accuracy": float(bal_acc),
                "f1_score": float(f1),
            },
            "sklearn_version": sklearn.__version__,
            "saved_at": datetime.datetime.now().isoformat(),
        }

        joblib.dump(artifact, artifact_path, compress=3)
        print(f"\nSaved artifact to: {artifact_path}")

        # Step 6: Load artifact back and verify integrity
        loaded_artifact = joblib.load(artifact_path)
        assert loaded_artifact["sklearn_version"] == sklearn.__version__, (
            "Scikit-learn version mismatch detected!"
        )

        loaded_model = loaded_artifact["model"]
        loaded_preds = loaded_model.predict(X_test)

        assert np.array_equal(original_preds, loaded_preds), (
            "Loaded model predictions do not match original model!"
        )
        print("Verification passed: Loaded predictions match original 100%.")

        # Step 7: Predict on new raw unseen applicants
        new_applicants = pd.DataFrame({
            "annual_income": [95000.0, np.nan, 32000.0],
            "credit_score": [780.0, 690.0, np.nan],
            "debt_to_income": [0.18, 0.30, 0.58],
            "employment_status": ["Full-Time", None, "Part-Time"],
        })

        # Ensure column order matches training metadata
        new_applicants = new_applicants[loaded_artifact["feature_names"]]

        new_preds = loaded_model.predict(new_applicants)
        new_probs = loaded_model.predict_proba(new_applicants)[:, 1]

        print("\n=== New Unseen Applicants Inference ===")
        for i, (pred, prob) in enumerate(zip(new_preds, new_probs), start=1):
            status = "Approved" if pred == 1 else "Rejected"
            print(f"Applicant {i}: {status} (Approval Probability: {prob * 100:.2f}%)")


if __name__ == "__main__":
    main()