import shutil
import traci

print("=== FlowSync AI: SUMO Connection Test ===")

sumo_binary = shutil.which("sumo")

if sumo_binary is None:
    raise RuntimeError("SUMO was not found in PATH.")

print(f"SUMO executable: {sumo_binary}")

# Start SUMO with a minimal empty network.
# --remote-port is handled automatically by TraCI.
traci.start([
    sumo_binary,
    "--no-step-log",
    "--net-file", "research/sumo/test.net.xml",
])

print("TraCI connection: SUCCESS")

traci.simulationStep()

print("SUMO simulation step: SUCCESS")

traci.close()

print("SUMO closed successfully")
print("=== TEST PASSED ===")