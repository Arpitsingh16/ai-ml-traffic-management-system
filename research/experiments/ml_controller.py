"""
FlowSync AI - Random Forest Traffic Signal Controller

Uses the trained Random Forest regression model to
predict the green-time duration for each green phase.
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
from research.experiments.ml_features import TrafficFeatureExtractor


class RandomForestController(BaseController):
    """
    ML-based traffic signal controller using a
    trained Random Forest regressor.
    """

    name = "random_forest"

    MODEL_PATH = Path(
        "research/models/random_forest_green_time.joblib"
    )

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

    GREEN_PHASES = {
        0,
        2,
    }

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
        Load the trained Random Forest model.
        """

        if not self.MODEL_PATH.exists():

            raise FileNotFoundError(
                "Random Forest model not found: "
                f"{self.MODEL_PATH}"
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
            "[ML] Random Forest model loaded."
        )

        print(
            f"[ML] Model path: "
            f"{self.MODEL_PATH}"
        )

        print(
            f"[ML] Initial traffic-light phase: "
            f"{current_phase}"
        )

    # ---------------------------------------------------------------
    # Update controller
    # ---------------------------------------------------------------

    def update(
        self,
        simulation_time,
    ):
        """
        Make an ML green-time decision when a new
        green phase begins.
        """

        if self.model is None:

            raise RuntimeError(
                "RandomForestController has not been initialized."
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
        # Detect beginning of a new green phase.
        # -----------------------------------------------------------

        new_green_phase = (
            current_phase != self.last_phase
        )

        if not new_green_phase:

            self.last_phase = current_phase

            return

        # -----------------------------------------------------------
        # Extract current traffic state.
        # -----------------------------------------------------------

        features = (
            self.feature_extractor.extract()
        )

        # -----------------------------------------------------------
        # Build a pandas DataFrame so that the
        # feature names match model training.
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
        # Enforce configured safety bounds.
        # -----------------------------------------------------------

        prediction = max(
            MIN_GREEN,
            min(
                MAX_GREEN,
                prediction,
            ),
        )

        # -----------------------------------------------------------
        # Apply predicted duration to current phase.
        # -----------------------------------------------------------

        traci.trafficlight.setPhaseDuration(
            self.traffic_light_id,
            prediction,
        )

        self.last_prediction = prediction

        # -----------------------------------------------------------
        # Logging.
        # -----------------------------------------------------------

        print(
            f"[ML] "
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
        Finalize the controller.
        """

        pass