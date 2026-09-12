"""
FlowSync AI - Grouped Cross-Validation of ML Models

Evaluates:
1. Decision Tree Regressor
2. Random Forest Regressor
3. XGBoost Regressor

Uses GroupKFold so observations from the same
scenario + seed simulation episode never appear
in both training and validation data.

Metrics:
- MAE
- RMSE
- R²
- Mean ± SD
- 95% confidence interval for MAE/RMSE/R²
"""

from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)
from sklearn.model_selection import GroupKFold
from sklearn.tree import DecisionTreeRegressor

from xgboost import XGBRegressor


# ============================================================
# Configuration
# ============================================================

DATASET_PATH = Path("research/results/ml_dataset.csv")
RESULTS_DIR = Path("research/results")

RANDOM_STATE = 42
N_SPLITS = 5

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
# Models
# ============================================================

def create_models():

    return {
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


# ============================================================
# 95% confidence interval
# ============================================================

def confidence_interval(values):

    values = np.asarray(values, dtype=float)

    n = len(values)

    mean = np.mean(values)

    std = np.std(
        values,
        ddof=1,
    )

    standard_error = std / np.sqrt(n)

    # t critical value for 95% CI, df = 4
    t_critical = 2.776445

    margin = t_critical * standard_error

    return (
        mean - margin,
        mean + margin,
    )


# ============================================================
# Main
# ============================================================

def main():

    print("=" * 60)
    print("FLOWSYNC AI - GROUPED ML CROSS-VALIDATION")
    print("=" * 60)

    # --------------------------------------------------------
    # Load dataset
    # --------------------------------------------------------

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATASET_PATH.resolve()}"
        )

    df = pd.read_csv(DATASET_PATH)

    print(f"\nDataset rows: {len(df)}")

    # --------------------------------------------------------
    # Prepare data
    # --------------------------------------------------------

    X = df[FEATURES].copy()
    y = df[TARGET].copy()

    groups = (
        df["scenario"].astype(str)
        + "_seed_"
        + df["seed"].astype(str)
    )

    print(f"Simulation groups: {groups.nunique()}")
    print(f"Cross-validation folds: {N_SPLITS}")

    # --------------------------------------------------------
    # GroupKFold
    # --------------------------------------------------------

    group_kfold = GroupKFold(
        n_splits=N_SPLITS
    )

    models = create_models()

    all_results = []

    # --------------------------------------------------------
    # Cross-validation
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("CROSS-VALIDATION")
    print("=" * 60)

    for model_name, model_template in models.items():

        print(
            f"\n{'-' * 60}\n"
            f"MODEL: {model_name}\n"
            f"{'-' * 60}"
        )

        fold_mae = []
        fold_rmse = []
        fold_r2 = []

        for fold, (train_idx, test_idx) in enumerate(
            group_kfold.split(
                X,
                y,
                groups,
            ),
            start=1,
        ):

            X_train = X.iloc[train_idx]
            X_test = X.iloc[test_idx]

            y_train = y.iloc[train_idx]
            y_test = y.iloc[test_idx]

            train_groups = set(
                groups.iloc[train_idx]
            )

            test_groups = set(
                groups.iloc[test_idx]
            )

            overlap = train_groups.intersection(
                test_groups
            )

            if overlap:
                raise RuntimeError(
                    f"Group leakage detected in fold {fold}: "
                    f"{overlap}"
                )

            # Create a fresh model for every fold.
            model = model_template.__class__(
                **model_template.get_params()
            )

            model.fit(
                X_train,
                y_train,
            )

            predictions = model.predict(
                X_test
            )

            mae = mean_absolute_error(
                y_test,
                predictions,
            )

            rmse = np.sqrt(
                mean_squared_error(
                    y_test,
                    predictions,
                )
            )

            r2 = r2_score(
                y_test,
                predictions,
            )

            fold_mae.append(mae)
            fold_rmse.append(rmse)
            fold_r2.append(r2)

            print(
                f"Fold {fold}: "
                f"MAE={mae:.4f}s, "
                f"RMSE={rmse:.4f}s, "
                f"R²={r2:.4f}"
            )

        # ----------------------------------------------------
        # Summary statistics
        # ----------------------------------------------------

        mae_ci = confidence_interval(
            fold_mae
        )

        rmse_ci = confidence_interval(
            fold_rmse
        )

        r2_ci = confidence_interval(
            fold_r2
        )

        result = {
            "model": model_name,

            "MAE_mean_s": np.mean(
                fold_mae
            ),

            "MAE_std_s": np.std(
                fold_mae,
                ddof=1,
            ),

            "MAE_CI95_lower_s": mae_ci[0],
            "MAE_CI95_upper_s": mae_ci[1],

            "RMSE_mean_s": np.mean(
                fold_rmse
            ),

            "RMSE_std_s": np.std(
                fold_rmse,
                ddof=1,
            ),

            "RMSE_CI95_lower_s": rmse_ci[0],
            "RMSE_CI95_upper_s": rmse_ci[1],

            "R2_mean": np.mean(
                fold_r2
            ),

            "R2_std": np.std(
                fold_r2,
                ddof=1,
            ),

            "R2_CI95_lower": r2_ci[0],
            "R2_CI95_upper": r2_ci[1],
        }

        all_results.append(result)

        print("\nCross-validation summary:")

        print(
            f"MAE : "
            f"{result['MAE_mean_s']:.4f} ± "
            f"{result['MAE_std_s']:.4f} s"
        )

        print(
            f"RMSE: "
            f"{result['RMSE_mean_s']:.4f} ± "
            f"{result['RMSE_std_s']:.4f} s"
        )

        print(
            f"R²  : "
            f"{result['R2_mean']:.4f} ± "
            f"{result['R2_std']:.4f}"
        )

        print(
            f"MAE 95% CI : "
            f"[{mae_ci[0]:.4f}, "
            f"{mae_ci[1]:.4f}]"
        )

        print(
            f"RMSE 95% CI: "
            f"[{rmse_ci[0]:.4f}, "
            f"{rmse_ci[1]:.4f}]"
        )

        print(
            f"R² 95% CI  : "
            f"[{r2_ci[0]:.4f}, "
            f"{r2_ci[1]:.4f}]"
        )

    # --------------------------------------------------------
    # Overall comparison
    # --------------------------------------------------------

    results_df = pd.DataFrame(
        all_results
    )

    results_df = results_df.sort_values(
        by="MAE_mean_s",
        ascending=True,
    ).reset_index(drop=True)

    print("\n" + "=" * 60)
    print("OVERALL CROSS-VALIDATION COMPARISON")
    print("=" * 60)

    display_columns = [
        "model",
        "MAE_mean_s",
        "MAE_std_s",
        "RMSE_mean_s",
        "RMSE_std_s",
        "R2_mean",
        "R2_std",
    ]

    print(
        results_df[display_columns].to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}",
        )
    )

    # --------------------------------------------------------
    # Best model
    # --------------------------------------------------------

    best_model = results_df.iloc[0]["model"]

    print("\n" + "=" * 60)
    print("CROSS-VALIDATION RESULT")
    print("=" * 60)

    print(
        f"Best model by lowest mean MAE: "
        f"{best_model}"
    )

    # --------------------------------------------------------
    # Save results
    # --------------------------------------------------------

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path = (
        RESULTS_DIR
        / "ml_cross_validation_results.csv"
    )

    results_df.to_csv(
        output_path,
        index=False,
    )

    print(
        f"\nResults saved to:\n"
        f"  {output_path.resolve()}"
    )

    # --------------------------------------------------------
    # Final status
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("GROUPED CROSS-VALIDATION: PASS")
    print("=" * 60)


if __name__ == "__main__":
    main()