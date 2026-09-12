import shutil
import traci

print("=== FlowSync AI: Signal Program Inspection ===")

sumo_binary = shutil.which("sumo")

traci.start([
    sumo_binary,
    "--no-step-log",
    "-c",
    "research/sumo/flowsync.sumocfg",
])

tls_id = "center"

programs = traci.trafficlight.getAllProgramLogics(tls_id)

print(f"Traffic light: {tls_id}")
print(f"Number of programs: {len(programs)}")

for program in programs:
    print()
    print(f"Program ID: {program.programID}")
    print(f"Program type: {program.type}")
    print(f"Current phase index: {program.currentPhaseIndex}")

    for index, phase in enumerate(program.phases):
        print(
            f"  Phase {index}: "
            f"duration={phase.duration}s, "
            f"state={phase.state}"
        )

traci.close()

print()
print("=== INSPECTION COMPLETE ===")