import shutil
import traci

print("=== FlowSync AI: SUMO Metrics Test ===")

sumo_binary = shutil.which("sumo")

if sumo_binary is None:
    raise RuntimeError("SUMO was not found in PATH.")

traci.start([
    sumo_binary,
    "--no-step-log",
    "-c",
    "research/sumo/flowsync.sumocfg",
])

print("SUMO started successfully.")

tls_id = "center"

total_steps = 0

while traci.simulation.getMinExpectedNumber() > 0:
    traci.simulationStep()
    total_steps += 1

print(f"Simulation steps completed: {total_steps}")

# ---------------------------------------------------------
# Collect basic simulation statistics
# ---------------------------------------------------------

vehicle_ids = traci.vehicle.getIDList()

print(f"Vehicles currently in simulation: {len(vehicle_ids)}")

# SUMO's built-in simulation statistics
departed = traci.simulation.getDepartedNumber()
arrived = traci.simulation.getArrivedNumber()

print(f"Vehicles departed in final step: {departed}")
print(f"Vehicles arrived in final step: {arrived}")

# Traffic light state
final_phase = traci.trafficlight.getPhase(tls_id)
final_state = traci.trafficlight.getRedYellowGreenState(tls_id)

print(f"Final traffic-light phase: {final_phase}")
print(f"Final traffic-light state: {final_state}")

traci.close()

print("SUMO closed successfully.")
print("=== METRICS TEST COMPLETE ===")