import shutil
import traci

print("=== FlowSync AI: SUMO Traffic Light Inspection ===")

sumo_binary = shutil.which("sumo")

if sumo_binary is None:
    raise RuntimeError("SUMO was not found in PATH.")

traci.start([
    sumo_binary,
    "--no-step-log",
    "-c",
    "research/sumo/flowsync.sumocfg",
])

print("TraCI connection: SUCCESS")

# Find all traffic lights in the SUMO network
traffic_lights = traci.trafficlight.getIDList()

print(f"Traffic light IDs: {traffic_lights}")

if not traffic_lights:
    traci.close()
    raise RuntimeError("No traffic lights were found in the SUMO network.")

# Inspect the first traffic light
tls_id = traffic_lights[0]

print(f"Using traffic light: {tls_id}")

# Current phase
current_phase = traci.trafficlight.getPhase(tls_id)
print(f"Current phase index: {current_phase}")

# Current complete signal state
current_state = traci.trafficlight.getRedYellowGreenState(tls_id)
print(f"Current signal state: {current_state}")

# Number of phases
program = traci.trafficlight.getAllProgramLogics(tls_id)[0]
print(f"Number of phases: {len(program.phases)}")

for index, phase in enumerate(program.phases):
    print(
        f"Phase {index}: "
        f"duration={phase.duration}s, "
        f"state={phase.state}"
    )

traci.close()

print("SUMO closed successfully")
print("=== INSPECTION COMPLETE ===")