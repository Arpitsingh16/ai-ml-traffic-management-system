"""
FlowSync AI Research Experiment Configuration

This file contains the common parameters used by all
research experiments.

Do not put controller-specific logic here.
"""

# ============================================================
# SUMO
# ============================================================

SUMO_CONFIG = "research/sumo/flowsync.sumocfg"

TRAFFIC_LIGHT_ID = "center"


# ============================================================
# Experiment horizon
# ============================================================

# All controllers must use the same evaluation horizon.
SIMULATION_END = 600


# ============================================================
# Fixed-time controller
# ============================================================

FIXED_NS_GREEN = 30.0
FIXED_EW_GREEN = 30.0

YELLOW_DURATION = 3.0


# ============================================================
# FlowSync rule-based adaptive controller
# ============================================================

MIN_GREEN = 10.0
MAX_GREEN = 120.0

SECONDS_PER_QUEUED_VEHICLE = 2.0


# ============================================================
# Queue definition
# ============================================================

# A vehicle travelling slower than this threshold is
# considered queued for the research experiment.

QUEUE_SPEED_THRESHOLD = 0.1


# ============================================================
# Output directory
# ============================================================

RESULTS_DIR = "research/results"


# ============================================================
# Controller names
# ============================================================

FIXED_TIME_CONTROLLER = "fixed_time"

RULE_BASED_CONTROLLER = "rule_based_adaptive"


# ============================================================
# Research experiment metadata
# ============================================================

PROJECT_NAME = "FlowSync AI"

EXPERIMENT_VERSION = "pilot_v1"