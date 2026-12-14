
import matplotlib.pyplot as plt

from sklearn.datasets import make_classification
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.calibration import calibration_curve, CalibrationDisplay
from sklearn.metrics import brier_score_loss, log_loss

X, y = make_classification(
    n_samples=2000,
    n_features=10,
    n_informative=6,
    n_redundant=2,
    weights=[0.80, 0.20],
    random_state=42
)

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, stratify=y, random_state=42
)

model = make_pipeline(
    StandardScaler(),
    LogisticRegression(max_iter=1000)
)

model.fit(X_train, y_train)

probabilities = model.predict_proba(X_test)[:, 1]

# Calibration curve
fraction_positive, mean_predicted = calibration_curve(
    y_test,
    probabilities,
    n_bins=10,
    strategy="uniform"
)

plt.figure(figsize=(7, 5))
plt.plot(mean_predicted, fraction_positive, marker="o", label="Model")
plt.plot([0, 1], [0, 1], "--", label="Perfect calibration")
plt.xlabel("Mean Predicted Probability")
plt.ylabel("Fraction of Positive Outcomes")
plt.title("Calibration Curve")
plt.legend()
plt.grid()
plt.show()

# Calibration metrics
brier = brier_score_loss(y_test, probabilities)
loss = log_loss(y_test, probabilities)

print("Brier Score:", round(brier, 4))
print("Log Loss:", round(loss, 4))

# CalibrationDisplay
CalibrationDisplay.from_predictions(
    y_test,
    probabilities,
    n_bins=10,
    strategy="uniform"
)

plt.title("Calibration Display")
plt.grid()
plt.show()
