import shutil
import traci

print("=== FlowSync AI: Dynamic Signal Control Test ===")

sumo_binary = shutil.which("sumo")

if sumo_binary is None:
    raise RuntimeError("SUMO was not found in PATH.")

traci.start([
    sumo_binary,
    "--no-step-log",
    "-c",
    "research/sumo/flowsync.sumocfg",
])

tls_id = "center"

print(f"Connected to traffic light: {tls_id}")

# ---------------------------------------------------------
# Phase 0 = North/South green
# Phase 1 = North/South yellow
# Phase 2 = East/West green
# Phase 3 = East/West yellow
# ---------------------------------------------------------

# Give North/South green for 90 seconds
traci.trafficlight.setPhaseDuration(tls_id, 90)

print("Set current phase duration to 90 seconds.")

# Run 10 simulation steps
for step in range(10):
    traci.simulationStep()

print("10 simulation steps completed.")

# Switch to East/West green
traci.trafficlight.setPhase(tls_id, 2)

# Give East/West green for 18 seconds
traci.trafficlight.setPhaseDuration(tls_id, 18)

print("Switched to East/West green.")
print("Set East/West green duration to 18 seconds.")

# Run another 10 simulation steps
for step in range(10):
    traci.simulationStep()

print("Another 10 simulation steps completed.")

traci.close()

print("SUMO closed successfully.")
print("=== DYNAMIC SIGNAL TEST PASSED ===")