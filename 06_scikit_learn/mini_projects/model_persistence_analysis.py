"""
Day 16 Mini-Project: Model Persistence & Inference Consistency Analysis

Objective:
Compare a broken persistence workflow (saving only the classifier and refitting
preprocessing on new data) against a proper persistence workflow (saving the entire
fitted Pipeline with joblib), and measure serialization speed, file size across
compression levels, and inference latency.
"""

import datetime
import os
import tempfile
import time
import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


def generate_customer_retention_data(n_samples: int = 1500, random_state: int = 42) -> tuple[pd.DataFrame, np.ndarray]:
    """Generates a realistic imbalanced customer churn dataset."""
    rng = np.random.default_rng(random_state)

    tenure_months = rng.integers(1, 72, size=n_samples).astype(float)
    monthly_charges = rng.normal(75, 28, size=n_samples).clip(20, 160)
    total_calls = rng.poisson(lam=2.5, size=n_samples).astype(float)
    plan_tier = rng.choice(["Basic", "Standard", "Premium"], p=[0.45, 0.35, 0.20], size=n_samples)
    payment_method = rng.choice(["AutoPay", "Card", "Cash"], p=[0.50, 0.30, 0.20], size=n_samples)

    # Inject missing values
    for col in [tenure_months, monthly_charges, total_calls]:
        missing_idx = rng.choice(n_samples, size=int(0.06 * n_samples), replace=False)
        col[missing_idx] = np.nan

    # Non-linear churn signal (~27% positive class)
    risk_score = (
        -0.045 * np.nan_to_num(tenure_months, nan=30.0)
        + 0.025 * np.nan_to_num(monthly_charges, nan=75.0)
        + 0.38 * np.nan_to_num(total_calls, nan=2.0)
        + np.where(plan_tier == "Basic", 0.65, -0.45)
        + np.where(payment_method == "Cash", 0.75, -0.30)
        - 1.35
    )
    churn_prob = 1 / (1 + np.exp(-risk_score))
    y = (rng.random(n_samples) < churn_prob).astype(int)

    X = pd.DataFrame({
        "tenure_months": tenure_months,
        "monthly_charges": monthly_charges,
        "total_calls": total_calls,
        "plan_tier": plan_tier,
        "payment_method": payment_method,
    })
    return X, y


def build_training_pipeline() -> Pipeline:
    """Constructs the complete preprocessing + classifier pipeline."""
    numeric_features = ["tenure_months", "monthly_charges", "total_calls"]
    categorical_features = ["plan_tier", "payment_method"]

    numeric_pipe = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])

    categorical_pipe = Pipeline(steps=[
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore")),
    ])

    preprocessor = ColumnTransformer(transformers=[
        ("num", numeric_pipe, numeric_features),
        ("cat", categorical_pipe, categorical_features),
    ])

    return Pipeline(steps=[
        ("preprocessor", preprocessor),
        ("classifier", LogisticRegression(max_iter=1000, random_state=42)),
    ])


def benchmark_compression_levels(artifact: dict, directory: str) -> str:
    """Tests joblib save time, load time, and file size across compression levels."""
    print("\n=== 2. Joblib Compression & Speed Benchmark ===")
    print(f"{'Compress':<10} | {'File Size (Bytes)':<18} | {'Save (ms)':<12} | {'Load (ms)':<12}")
    print("-" * 60)

    best_path = ""
    for level in [0, 3, 6]:
        path = os.path.join(directory, f"model_compress_{level}.joblib")

        t0 = time.perf_counter()
        joblib.dump(artifact, path, compress=level)
        save_ms = (time.perf_counter() - t0) * 1000

        t1 = time.perf_counter()
        _ = joblib.load(path)
        load_ms = (time.perf_counter() - t1) * 1000

        size_bytes = os.path.getsize(path)
        print(f"{level:<10} | {size_bytes:<18,} | {save_ms:<12.2f} | {load_ms:<12.2f}")

        if level == 3:
            best_path = path

    return best_path


def demonstrate_broken_vs_proper_persistence(
    best_pipeline: Pipeline,
    X_train: pd.DataFrame,
    X_test: pd.DataFrame,
    y_test: np.ndarray,
    directory: str,
) -> None:
    """
    Demonstrates why saving ONLY the classifier (and refitting preprocessing on test/new data)
    corrupts predictions compared to saving the entire fitted Pipeline.
    """
    print("\n=== 3. Broken vs. Proper Persistence Comparison ===")

    # Proper approach: predictions from the saved end-to-end Pipeline
    proper_preds = best_pipeline.predict(X_test)
    proper_f1 = f1_score(y_test, proper_preds)
    proper_bal_acc = balanced_accuracy_score(y_test, proper_preds)

    # Broken approach: someone saves ONLY the trained classifier step
    isolated_classifier = best_pipeline.named_steps["classifier"]
    broken_model_path = os.path.join(directory, "broken_classifier_only.joblib")
    joblib.dump(isolated_classifier, broken_model_path)

    # Later, at inference time, they mistakenly fit a fresh preprocessor on a small incoming batch
    small_incoming_batch = X_test.iloc[:5].copy()
    small_incoming_y = y_test[:5]

    fresh_preprocessor = build_training_pipeline().named_steps["preprocessor"]
    # BUG: fitting on incoming inference batch instead of using training statistics
    X_batch_wrongly_transformed = fresh_preprocessor.fit_transform(small_incoming_batch)

    loaded_isolated_clf = joblib.load(broken_model_path)
    try:
        broken_batch_preds = loaded_isolated_clf.predict(X_batch_wrongly_transformed)
        proper_batch_preds = best_pipeline.predict(small_incoming_batch)
        mismatch_count = int(np.sum(broken_batch_preds != proper_batch_preds))
        print(f"Small batch (5 rows) mismatch count due to refitting preprocessing: {mismatch_count}/5")
        print(f"Proper batch predictions: {proper_batch_preds.tolist()}")
        print(f"Broken batch predictions: {broken_batch_preds.tolist()}")
        print(f"Actual ground truth:      {small_incoming_y.tolist()}")
    except ValueError as err:
        print(f"Broken persistence crashed due to feature dimension mismatch: {err}")

    print(f"\nFull Test Set (Proper Saved Pipeline) -> Balanced Acc: {proper_bal_acc * 100:.2f}%, F1: {proper_f1 * 100:.2f}%")


def main() -> None:
    print("=== 1. Training & Tuning End-to-End Customer Churn Pipeline ===")
    X, y = generate_customer_retention_data(n_samples=1500, random_state=42)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    pipeline = build_training_pipeline()

    # Tune regularization strength inside cross-validation (no leakage)
    param_grid = {
        "classifier__C": [0.1, 1.0, 10.0],
        "classifier__class_weight": [None, "balanced"],
    }

    grid_search = GridSearchCV(
        estimator=pipeline,
        param_grid=param_grid,
        cv=5,
        scoring="f1",
        n_jobs=-1,
    )
    grid_search.fit(X_train, y_train)

    best_pipeline = grid_search.best_estimator_
    y_pred = best_pipeline.predict(X_test)

    metrics = {
        "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
        "balanced_accuracy": round(float(balanced_accuracy_score(y_test, y_pred)), 4),
        "f1_score": round(float(f1_score(y_test, y_pred)), 4),
    }

    print(f"Best Hyperparameters: {grid_search.best_params_}")
    print(f"Test Accuracy:          {metrics['accuracy'] * 100:.2f}%")
    print(f"Test Balanced Accuracy: {metrics['balanced_accuracy'] * 100:.2f}%")
    print(f"Test F1-score:          {metrics['f1_score'] * 100:.2f}%")

    artifact = {
        "pipeline": best_pipeline,
        "best_params": grid_search.best_params_,
        "feature_names": list(X_train.columns),
        "metrics": metrics,
        "sklearn_version": sklearn.__version__,
        "saved_at": datetime.datetime.now().isoformat(),
    }

    with tempfile.TemporaryDirectory() as tmp_dir:
        recommended_path = benchmark_compression_levels(artifact, tmp_dir)

        demonstrate_broken_vs_proper_persistence(
            best_pipeline=best_pipeline,
            X_train=X_train,
            X_test=X_test,
            y_test=y_test,
            directory=tmp_dir,
        )

        # Final end-to-end reload & latency check
        loaded_bundle = joblib.load(recommended_path)
        production_pipeline = loaded_bundle["pipeline"]

        t_start = time.perf_counter()
        final_preds = production_pipeline.predict(X_test)
        inference_ms = (time.perf_counter() - t_start) * 1000

        assert np.array_equal(y_pred, final_preds), "Loaded predictions differ from original!"
        print(f"\n=== 4. Final Production Artifact Check ===")
        print(f"Loaded artifact trained on Scikit-learn {loaded_bundle['sklearn_version']}")
        print(f"Inference on {len(X_test)} rows completed in {inference_ms:.2f} ms with 100% prediction match.")


if __name__ == "__main__":
    main()