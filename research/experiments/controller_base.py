"""
FlowSync AI - Base Traffic Signal Controller

Defines the common interface used by all controllers.
"""


class BaseController:
    """
    Base class for traffic signal controllers.

    Every controller must implement the update() method.
    """

    name = "base_controller"

    def __init__(self, traffic_light_id):
        self.traffic_light_id = traffic_light_id

    def initialize(self):
        """
        Initialize the controller.

        Override this method if the controller requires
        initialization before simulation starts.
        """
        pass

    def update(self, simulation_time):
        """
        Update the traffic signal.

        Parameters
        ----------
        simulation_time : float
            Current SUMO simulation time.

        Returns
        -------
        None
        """
        raise NotImplementedError(
            "Controller must implement update()."
        )

    def finalize(self):
        """
        Finalize the controller after simulation.
        """
        pass