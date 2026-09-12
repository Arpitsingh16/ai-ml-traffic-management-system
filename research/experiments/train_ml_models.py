"""
FlowSync AI - ML Model Training

Trains and evaluates:
1. Decision Tree Regressor
2. Random Forest Regressor
3. XGBoost Regressor

The split is performed by scenario + seed group so that
observations from the same simulation episode cannot appear
in both training and test sets.

Target:
    optimal_green_time

Excluded from predictors:
    seed
    decision_time
    target_objective
"""

from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.tree import DecisionTreeRegressor
from sklearn.ensemble import RandomForestRegressor

from xgboost import XGBRegressor


# ============================================================
# Configuration
# ============================================================

DATASET_PATH = Path("research/results/ml_dataset.csv")
RESULTS_DIR = Path("research/results")

RANDOM_STATE = 42
TEST_SIZE = 0.20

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


# ============================================================
# Utility functions
# ============================================================

def calculate_metrics(y_true, y_pred):
    """Calculate regression evaluation metrics."""

    mae = mean_absolute_error(y_true, y_pred)

    rmse = np.sqrt(
        mean_squared_error(y_true, y_pred)
    )

    r2 = r2_score(y_true, y_pred)

    return {
        "MAE_s": mae,
        "RMSE_s": rmse,
        "R2": r2,
    }


def print_metrics(name, metrics):
    """Print model metrics."""

    print(f"\n{name}")
    print("-" * 40)
    print(f"MAE :  {metrics['MAE_s']:.4f} s")
    print(f"RMSE:  {metrics['RMSE_s']:.4f} s")
    print(f"R²  :  {metrics['R2']:.4f}")


# ============================================================
# Main
# ============================================================

def main():

    print("=" * 60)
    print("FLOWSYNC AI - ML MODEL TRAINING")
    print("=" * 60)

    # --------------------------------------------------------
    # Load dataset
    # --------------------------------------------------------

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH.resolve()}"
        )

    df = pd.read_csv(DATASET_PATH)

    print(f"\nDataset: {DATASET_PATH}")
    print(f"Rows: {len(df)}")

    # --------------------------------------------------------
    # Validate required columns
    # --------------------------------------------------------

    required_columns = FEATURES + [
        TARGET,
        "scenario",
        "seed",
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
    # Prepare X and y
    # --------------------------------------------------------

    X = df[FEATURES].copy()
    y = df[TARGET].copy()

    # --------------------------------------------------------
    # Create episode groups
    #
    # Each scenario + seed combination is one simulation
    # episode containing 20 decision states.
    # --------------------------------------------------------

    groups = (
        df["scenario"].astype(str)
        + "_seed_"
        + df["seed"].astype(str)
    )

    print(f"Simulation groups: {groups.nunique()}")

    # --------------------------------------------------------
    # Grouped train/test split
    # --------------------------------------------------------

    splitter = GroupShuffleSplit(
        n_splits=1,
        test_size=TEST_SIZE,
        random_state=RANDOM_STATE,
    )

    train_indices, test_indices = next(
        splitter.split(
            X,
            y,
            groups=groups,
        )
    )

    X_train = X.iloc[train_indices]
    X_test = X.iloc[test_indices]

    y_train = y.iloc[train_indices]
    y_test = y.iloc[test_indices]

    train_groups = groups.iloc[train_indices]
    test_groups = groups.iloc[test_indices]

    print("\n" + "=" * 60)
    print("TRAIN / TEST SPLIT")
    print("=" * 60)

    print(f"Training rows: {len(X_train)}")
    print(f"Testing rows : {len(X_test)}")

    print(f"Training groups: {train_groups.nunique()}")
    print(f"Testing groups : {test_groups.nunique()}")

    print("\nTraining groups:")

    for group in sorted(train_groups.unique()):
        print(f"  {group}")

    print("\nTesting groups:")

    for group in sorted(test_groups.unique()):
        print(f"  {group}")

    # --------------------------------------------------------
    # Verify no group leakage
    # --------------------------------------------------------

    overlap = set(train_groups.unique()).intersection(
        set(test_groups.unique())
    )

    if overlap:
        raise RuntimeError(
            f"Group leakage detected: {overlap}"
        )

    print("\nGroup leakage check: PASS")

    # --------------------------------------------------------
    # Model definitions
    # --------------------------------------------------------

    models = {

        "Decision Tree": DecisionTreeRegressor(
            max_depth=6,
            min_samples_leaf=5,
            random_state=RANDOM_STATE,
        ),

        "Random Forest": RandomForestRegressor(
            n_estimators=300,
            max_depth=10,
            min_samples_leaf=3,
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),

        "XGBoost": XGBRegressor(
            n_estimators=300,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            min_child_weight=3,
            objective="reg:squarederror",
            random_state=RANDOM_STATE,
            n_jobs=-1,
        ),
    }

    # --------------------------------------------------------
    # Train and evaluate
    # --------------------------------------------------------

    results = []
    predictions = pd.DataFrame(index=X_test.index)

    print("\n" + "=" * 60)
    print("MODEL TRAINING")
    print("=" * 60)

    for name, model in models.items():

        print(f"\nTraining {name}...")

        model.fit(
            X_train,
            y_train,
        )

        predictions[name] = model.predict(X_test)

        metrics = calculate_metrics(
            y_test,
            predictions[name],
        )

        print_metrics(
            name,
            metrics,
        )

        results.append(
            {
                "model": name,
                "MAE_s": metrics["MAE_s"],
                "RMSE_s": metrics["RMSE_s"],
                "R2": metrics["R2"],
            }
        )

    # --------------------------------------------------------
    # Results table
    # --------------------------------------------------------

    results_df = pd.DataFrame(results)

    results_df = results_df.sort_values(
        by="MAE_s",
        ascending=True,
    ).reset_index(drop=True)

    print("\n" + "=" * 60)
    print("MODEL COMPARISON")
    print("=" * 60)

    print(
        results_df.to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}",
        )
    )

    # --------------------------------------------------------
    # Best model
    # --------------------------------------------------------

    best_model_name = results_df.iloc[0]["model"]

    print("\n" + "=" * 60)
    print("BEST MODEL")
    print("=" * 60)

    print(f"Selected by lowest test MAE: {best_model_name}")

    # --------------------------------------------------------
    # Save metrics
    # --------------------------------------------------------

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    metrics_path = (
        RESULTS_DIR / "ml_model_comparison.csv"
    )

    results_df.to_csv(
        metrics_path,
        index=False,
    )

    # --------------------------------------------------------
    # Save test predictions
    # --------------------------------------------------------

    prediction_output = df.loc[
        X_test.index,
        [
            "scenario",
            "seed",
            "decision_time",
            TARGET,
        ],
    ].copy()

    prediction_output["decision_tree_prediction"] = (
        predictions["Decision Tree"]
    )

    prediction_output["random_forest_prediction"] = (
        predictions["Random Forest"]
    )

    prediction_output["xgboost_prediction"] = (
        predictions["XGBoost"]
    )

    prediction_path = (
        RESULTS_DIR / "ml_test_predictions.csv"
    )

    prediction_output.to_csv(
        prediction_path,
        index=False,
    )

    # --------------------------------------------------------
    # Feature importance
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("FEATURE IMPORTANCE")
    print("=" * 60)

    for name, model in models.items():

        if not hasattr(model, "feature_importances_"):
            continue

        importance = pd.Series(
            model.feature_importances_,
            index=FEATURES,
        ).sort_values(
            ascending=False
        )

        print(f"\n{name}:")
        print(
            importance.round(4).to_string()
        )

        importance_path = (
            RESULTS_DIR
            / f"{name.lower().replace(' ', '_')}_feature_importance.csv"
        )

        importance.to_csv(
            importance_path,
            header=["importance"],
        )

    # --------------------------------------------------------
    # Final output
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("TRAINING COMPLETE")
    print("=" * 60)

    print(
        f"Model comparison saved to:\n"
        f"  {metrics_path.resolve()}"
    )

    print(
        f"\nTest predictions saved to:\n"
        f"  {prediction_path.resolve()}"
    )

    print(
        f"\nBest model: {best_model_name}"
    )

    print("=" * 60)


if __name__ == "__main__":
    main()