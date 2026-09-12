"""Research experiment results for the controller-comparison dashboard."""

from __future__ import annotations

from fastapi import APIRouter

router = APIRouter(tags=["research"])


CONTROLLER_RESULTS = [
    {
        "controller": "Fixed-Time",
        "key": "fixed_time",
        "completion_rate": 93.46288,
        "waiting_time": 8.94308,
        "travel_time": 44.87096,
        "maximum_queue": 7.56,
        "average_speed": 9.65136,
        "throughput": 1196.4,
        "total_stops": 112.52,
        "stops_per_completed_vehicle": 0.55456,
    },
    {
        "controller": "Rule-Based Adaptive",
        "key": "rule_based_adaptive",
        "completion_rate": 94.19884,
        "waiting_time": 4.62476,
        "travel_time": 40.3958,
        "maximum_queue": 4.6,
        "average_speed": 10.29728,
        "throughput": 1204.56,
        "total_stops": 111.08,
        "stops_per_completed_vehicle": 0.54244,
    },
    {
        "controller": "Decision Tree",
        "key": "decision_tree",
        "completion_rate": 94.3338,
        "waiting_time": 4.50092,
        "travel_time": 40.27976,
        "maximum_queue": 6.16,
        "average_speed": 10.3148,
        "throughput": 1206.24,
        "total_stops": 109.8,
        "stops_per_completed_vehicle": 0.53932,
    },
    {
        "controller": "Random Forest",
        "key": "random_forest",
        "completion_rate": 94.14052,
        "waiting_time": 4.8884,
        "travel_time": 40.62304,
        "maximum_queue": 6.16,
        "average_speed": 10.2698,
        "throughput": 1203.36,
        "total_stops": 111.16,
        "stops_per_completed_vehicle": 0.54516,
    },
    {
        "controller": "XGBoost",
        "key": "xgboost",
        "completion_rate": 93.98392,
        "waiting_time": 5.11956,
        "travel_time": 40.81516,
        "maximum_queue": 6.16,
        "average_speed": 10.23404,
        "throughput": 1203.84,
        "total_stops": 108.4,
        "stops_per_completed_vehicle": 0.5326,
    },
]


ML_PREDICTION_RESULTS = [
    {
        "model": "Decision Tree",
        "mae": 3.4960,
        "rmse": 4.5792,
        "r2": 0.3703,
    },
    {
        "model": "Random Forest",
        "mae": 3.1754,
        "rmse": 4.2417,
        "r2": 0.4612,
    },
    {
        "model": "XGBoost",
        "mae": 3.1984,
        "rmse": 4.4878,
        "r2": 0.3967,
    },
]


SCENARIO_RESULTS = [
    {
        "scenario": "Balanced",
        "fixed_time_waiting": 8.6756,
        "rule_based_waiting": 4.3580,
        "decision_tree_waiting": 4.7118,
        "random_forest_waiting": 5.1264,
        "xgboost_waiting": 5.1362,
        "fixed_time_queue": 6.2,
        "rule_based_queue": 4.0,
        "decision_tree_queue": 6.0,
        "random_forest_queue": 6.0,
        "xgboost_queue": 6.0,
    },
    {
        "scenario": "East Heavy",
        "fixed_time_waiting": 9.1592,
        "rule_based_waiting": 4.6888,
        "decision_tree_waiting": 4.8906,
        "random_forest_waiting": 6.0854,
        "xgboost_waiting": 5.8292,
        "fixed_time_queue": 8.6,
        "rule_based_queue": 5.0,
        "decision_tree_queue": 7.0,
        "random_forest_queue": 7.0,
        "xgboost_queue": 7.0,
    },
    {
        "scenario": "High",
        "fixed_time_waiting": 9.4626,
        "rule_based_waiting": 5.8418,
        "decision_tree_waiting": 4.4218,
        "random_forest_waiting": 5.3578,
        "xgboost_waiting": 5.2134,
        "fixed_time_queue": 10.2,
        "rule_based_queue": 7.2,
        "decision_tree_queue": 8.0,
        "random_forest_queue": 8.0,
        "xgboost_queue": 8.0,
    },
    {
        "scenario": "Low",
        "fixed_time_waiting": 8.0042,
        "rule_based_waiting": 3.3134,
        "decision_tree_waiting": 3.6088,
        "random_forest_waiting": 3.0062,
        "xgboost_waiting": 4.3574,
        "fixed_time_queue": 4.0,
        "rule_based_queue": 2.0,
        "decision_tree_queue": 3.8,
        "random_forest_queue": 3.8,
        "xgboost_queue": 3.8,
    },
    {
        "scenario": "North Heavy",
        "fixed_time_waiting": 9.4138,
        "rule_based_waiting": 4.9218,
        "decision_tree_waiting": 4.8716,
        "random_forest_waiting": 4.8662,
        "xgboost_waiting": 5.0616,
        "fixed_time_queue": 8.8,
        "rule_based_queue": 4.8,
        "decision_tree_queue": 6.0,
        "random_forest_queue": 6.0,
        "xgboost_queue": 6.0,
    },
]


FRIEDMAN_TESTS = [
    {"metric": "Completion Rate", "p_value": 2.04e-05},
    {"metric": "Waiting Time", "p_value": 4.55e-12},
    {"metric": "Travel Time", "p_value": 1.13e-11},
    {"metric": "Maximum Queue", "p_value": 7.64e-17},
    {"metric": "Average Speed", "p_value": 5.38e-11},
    {"metric": "Throughput", "p_value": 2.04e-05},
    {"metric": "Total Stops", "p_value": 0.03757},
    {"metric": "Stops per Completed Vehicle", "p_value": 0.01640},
]


@router.get(
    "/research/controller-comparison",
    summary="Compare traffic signal controllers from the research experiment",
)
async def controller_comparison() -> dict[str, object]:
    """Return the reproducible five-controller research benchmark."""

    return {
        "experiment": {
            "name": "Machine-learning-based green-time prediction",
            "simulation": "SUMO",
            "horizon_seconds": 600,
            "scenarios": 5,
            "seeds_per_scenario": 5,
            "controller_runs": 125,
            "dataset_observations": 500,
            "candidate_evaluations": 5500,
        },
        "controllers": CONTROLLER_RESULTS,
        "ml_prediction": ML_PREDICTION_RESULTS,
        "scenarios": SCENARIO_RESULTS,
        "friedman_tests": FRIEDMAN_TESTS,
    }