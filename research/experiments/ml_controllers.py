"""
FlowSync AI - Machine Learning Traffic Signal Controllers

Controllers:
    - Decision Tree
    - Random Forest
    - XGBoost

All models predict green-time duration from the same
11 traffic-state features.
"""

from pathlib import Path

import joblib
import pandas as pd
import traci

from research.config import (
    MIN_GREEN,
    MAX_GREEN,
    TRAFFIC_LIGHT_ID,
)

from research.experiments.controller_base import BaseController

from research.experiments.ml_features import (
    TrafficFeatureExtractor,
)


class BaseMLController(BaseController):
    """
    Base class for all machine-learning controllers.
    """

    GREEN_PHASES = {
        0,
        2,
    }

    FEATURE_NAMES = [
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

    def __init__(
        self,
        traffic_light_id=TRAFFIC_LIGHT_ID,
    ):

        super().__init__(
            traffic_light_id
        )

        self.model = None

        self.feature_extractor = (
            TrafficFeatureExtractor(
                traffic_light_id
            )
        )

        self.last_phase = None

        self.last_prediction = None

    # ---------------------------------------------------------------
    # Initialize
    # ---------------------------------------------------------------

    def initialize(self):
        """
        Load the trained ML model.
        """

        if not self.MODEL_PATH.exists():

            raise FileNotFoundError(
                f"\n"
                f"ML model not found:\n"
                f"{self.MODEL_PATH}\n\n"
                f"Train the model before running "
                f"this controller."
            )

        self.model = joblib.load(
            self.MODEL_PATH
        )

        current_phase = (
            traci.trafficlight.getPhase(
                self.traffic_light_id
            )
        )

        self.last_phase = current_phase

        self.last_prediction = None

        print(
            f"[ML] {self.name} model loaded."
        )

        print(
            f"[ML] Model path: "
            f"{self.MODEL_PATH}"
        )

        print(
            f"[ML] Initial phase: "
            f"{current_phase}"
        )

    # ---------------------------------------------------------------
    # Update
    # ---------------------------------------------------------------

    def update(
        self,
        simulation_time,
    ):
        """
        Predict and apply green-time duration
        when a new green phase begins.
        """

        if self.model is None:

            raise RuntimeError(
                f"{self.name} controller "
                f"has not been initialized."
            )

        current_phase = (
            traci.trafficlight.getPhase(
                self.traffic_light_id
            )
        )

        # -----------------------------------------------------------
        # Ignore yellow phases.
        # -----------------------------------------------------------

        if current_phase not in self.GREEN_PHASES:

            self.last_phase = current_phase

            return

        # -----------------------------------------------------------
        # Detect new green phase.
        # -----------------------------------------------------------

        new_green_phase = (
            current_phase != self.last_phase
        )

        if not new_green_phase:

            self.last_phase = current_phase

            return

        # -----------------------------------------------------------
        # Extract traffic state.
        # -----------------------------------------------------------

        features = (
            self.feature_extractor.extract()
        )

        # -----------------------------------------------------------
        # Construct DataFrame with exactly the same
        # feature names used during model training.
        # -----------------------------------------------------------

        feature_values = {
            name: [
                features[name]
            ]
            for name in self.FEATURE_NAMES
        }

        X = pd.DataFrame(
            feature_values,
            columns=self.FEATURE_NAMES,
        )

        # -----------------------------------------------------------
        # Predict green time.
        # -----------------------------------------------------------

        prediction = float(
            self.model.predict(X)[0]
        )

        # -----------------------------------------------------------
        # Apply configured safety bounds.
        # -----------------------------------------------------------

        prediction = max(
            MIN_GREEN,
            min(
                MAX_GREEN,
                prediction,
            ),
        )

        # -----------------------------------------------------------
        # Apply predicted duration to the
        # currently active green phase.
        # -----------------------------------------------------------

        traci.trafficlight.setPhaseDuration(
            self.traffic_light_id,
            prediction,
        )

        self.last_prediction = prediction

        # -----------------------------------------------------------
        # Log decision.
        # -----------------------------------------------------------

        print(
            f"[{self.name.upper()}] "
            f"t={simulation_time:.1f}s "
            f"phase={current_phase} "
            f"NS_queue={features['ns_queue']} "
            f"EW_queue={features['ew_queue']} "
            f"total_queue={features['total_queue']} "
            f"predicted_green={prediction:.2f}s"
        )

        self.last_phase = current_phase

    # ---------------------------------------------------------------
    # Finalize
    # ---------------------------------------------------------------

    def finalize(self):
        """
        Finalize controller.
        """

        pass


# ===================================================================
# Decision Tree
# ===================================================================

class DecisionTreeController(BaseMLController):
    """
    Decision Tree regression controller.
    """

    name = "decision_tree"

    MODEL_PATH = Path(
        "research/models/"
        "decision_tree_green_time.joblib"
    )


# ===================================================================
# Random Forest
# ===================================================================

class RandomForestController(BaseMLController):
    """
    Random Forest regression controller.
    """

    name = "random_forest"

    MODEL_PATH = Path(
        "research/models/"
        "random_forest_green_time.joblib"
    )


# ===================================================================
# XGBoost
# ===================================================================

class XGBoostController(BaseMLController):
    """
    XGBoost regression controller.
    """

    name = "xgboost"

    MODEL_PATH = Path(
        "research/models/"
        "xgboost_green_time.joblib"
    )