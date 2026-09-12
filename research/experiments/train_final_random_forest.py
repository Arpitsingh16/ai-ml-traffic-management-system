"""
FlowSync AI - Final Random Forest Model

Trains the final Random Forest green-time predictor
using the complete 500-row ML dataset.

The model is selected based on the grouped cross-validation
results already completed.

Excluded from predictors:
    seed
    decision_time
    target_objective

Target:
    optimal_green_time
"""

from pathlib import Path

import joblib
import pandas as pd

from sklearn.ensemble import RandomForestRegressor


# ============================================================
# Configuration
# ============================================================

DATASET_PATH = Path(
    "research/results/ml_dataset.csv"
)

MODEL_DIR = Path(
    "research/models"
)

MODEL_PATH = (
    MODEL_DIR
    / "random_forest_green_time.joblib"
)

TARGET = "optimal_green_time"

FEATURES = [
    "ns_queue",
    "ew_queue",
    "ns_approaching",
    "ew_approaching",
    "ns_demand",
    "ew_demand",
    "current_phase",
    "current_phase_remaining_s",
    "total_queue",
    "queue_difference",
    "demand_ratio",
]

RANDOM_STATE = 42


# ============================================================
# Main
# ============================================================

def main():

    print("=" * 60)
    print("FLOWSYNC AI - FINAL RANDOM FOREST")
    print("=" * 60)

    # --------------------------------------------------------
    # Check dataset
    # --------------------------------------------------------

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found:\n"
            f"{DATASET_PATH.resolve()}"
        )

    # --------------------------------------------------------
    # Load dataset
    # --------------------------------------------------------

    df = pd.read_csv(
        DATASET_PATH
    )

    print(
        f"\nDataset rows: {len(df)}"
    )

    # --------------------------------------------------------
    # Validate columns
    # --------------------------------------------------------

    required_columns = FEATURES + [
        TARGET
    ]

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            "Missing required columns:\n"
            + "\n".join(
                f"  - {column}"
                for column in missing_columns
            )
        )

    # --------------------------------------------------------
    # Prepare training data
    # --------------------------------------------------------

    X = df[FEATURES].copy()

    y = df[TARGET].copy()

    print(
        f"Training features: {len(FEATURES)}"
    )

    print(
        f"Target: {TARGET}"
    )

    # --------------------------------------------------------
    # Create final model
    # --------------------------------------------------------

    model = RandomForestRegressor(
        n_estimators=300,
        max_depth=10,
        min_samples_leaf=3,
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )

    print(
        "\nTraining final Random Forest..."
    )

    # --------------------------------------------------------
    # Train using ALL 500 observations
    # --------------------------------------------------------

    model.fit(
        X,
        y,
    )

    # --------------------------------------------------------
    # Create model directory
    # --------------------------------------------------------

    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    # --------------------------------------------------------
    # Save model
    # --------------------------------------------------------

    joblib.dump(
        model,
        MODEL_PATH,
    )

    # --------------------------------------------------------
    # Verify saved model
    # --------------------------------------------------------

    if not MODEL_PATH.exists():
        raise RuntimeError(
            "Model file was not created."
        )

    loaded_model = joblib.load(
        MODEL_PATH
    )

    # --------------------------------------------------------
    # Test prediction
    # --------------------------------------------------------

    sample_prediction = loaded_model.predict(
        X.iloc[:1]
    )[0]

    print("\n" + "=" * 60)
    print("FINAL MODEL")
    print("=" * 60)

    print(
        f"Training observations: {len(X)}"
    )

    print(
        f"Features: {len(FEATURES)}"
    )

    print(
        f"Trees: {loaded_model.n_estimators}"
    )

    print(
        f"Maximum depth: {loaded_model.max_depth}"
    )

    print(
        f"Minimum samples per leaf: "
        f"{loaded_model.min_samples_leaf}"
    )

    print(
        f"\nTest prediction from saved model: "
        f"{sample_prediction:.2f} s"
    )

    print(
        f"\nModel saved to:\n"
        f"  {MODEL_PATH.resolve()}"
    )

    # --------------------------------------------------------
    # Feature importance
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("FINAL MODEL FEATURE IMPORTANCE")
    print("=" * 60)

    importance = (
        pd.Series(
            loaded_model.feature_importances_,
            index=FEATURES,
        )
        .sort_values(
            ascending=False
        )
    )

    print(
        importance.round(4).to_string()
    )

    # --------------------------------------------------------
    # Final status
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("FINAL RANDOM FOREST MODEL: PASS")
    print("=" * 60)


if __name__ == "__main__":
    main()