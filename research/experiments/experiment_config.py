"""
FlowSync AI - Research Experiment Configuration

Defines reproducible traffic scenarios and random seeds
for controller comparison experiments.
"""

from research.config import SIMULATION_END


# ============================================================
# Experiment settings
# ============================================================

EXPERIMENT_NAME = "FlowSync AI Controller Comparison"

SIMULATION_HORIZON = SIMULATION_END

# Pilot seeds.
# We will increase the number for the final statistical study.
RANDOM_SEEDS = [
    1,
    2,
    3,
    4,
    5,
]


# ============================================================
# Traffic demand scenarios
# ============================================================

TRAFFIC_SCENARIOS = {
    "low": {
        "north": 150,
        "south": 150,
        "east": 150,
        "west": 150,
    },

    "balanced": {
        "north": 300,
        "south": 300,
        "east": 300,
        "west": 300,
    },

    "high": {
        "north": 450,
        "south": 450,
        "east": 450,
        "west": 450,
    },

    "north_heavy": {
        "north": 600,
        "south": 200,
        "east": 300,
        "west": 300,
    },

    "east_heavy": {
        "north": 300,
        "south": 300,
        "east": 600,
        "west": 200,
    },
}


# ============================================================
# Controller names
# ============================================================

CONTROLLERS = [
    "fixed_time",
    "rule_based_adaptive",
    "decision_tree",
    "random_forest",
    "xgboost",
]