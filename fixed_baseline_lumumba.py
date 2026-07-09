import os
import sys

if "SUMO_HOME" not in os.environ:
    sys.exit("Erreur : SUMO_HOME n'est pas défini.")

tools = os.path.join(os.environ["SUMO_HOME"], "tools")
sys.path.append(tools)

import traci


SUMO_BINARY = "sumo"
SUMO_CONFIG = "lumumba_kimbangu_adaptive.sumocfg"
TLS_ID = "435375384"

SIMULATION_END = 7200

# Programme fixe non optimisé :
# phase 0 : vert axe A
# phase 1 : orange axe A
# phase 2 : vert axe B
# phase 3 : orange axe B
PHASE_A_GREEN = 0
PHASE_A_YELLOW = 1
PHASE_B_GREEN = 2
PHASE_B_YELLOW = 3

GREEN_A = 70
YELLOW_A = 6
GREEN_B = 25
YELLOW_B = 6


def run_phase(phase_id, duration):
    traci.trafficlight.setPhase(TLS_ID, phase_id)

    for _ in range(duration):
        if traci.simulation.getTime() >= SIMULATION_END:
            return False

        if traci.simulation.getMinExpectedNumber() <= 0:
            return False

        traci.simulationStep()

    return True


def main():
    sumo_cmd = [
        SUMO_BINARY,
        "-c", SUMO_CONFIG,
        "--end", str(SIMULATION_END),
        "--tripinfo-output", "tripinfo_fixed_baseline.xml",
        "--summary-output", "summary_fixed_baseline.xml",
        "--queue-output", "queue_fixed_baseline.xml",
    ]

    traci.start(sumo_cmd)

    while traci.simulation.getTime() < SIMULATION_END and traci.simulation.getMinExpectedNumber() > 0:
        if not run_phase(PHASE_A_GREEN, GREEN_A):
            break
        if not run_phase(PHASE_A_YELLOW, YELLOW_A):
            break
        if not run_phase(PHASE_B_GREEN, GREEN_B):
            break
        if not run_phase(PHASE_B_YELLOW, YELLOW_B):
            break

    traci.close()

    print("Simulation feux fixes non optimisés terminée.")
    print("Fichiers générés :")
    print("- tripinfo_fixed_baseline.xml")
    print("- summary_fixed_baseline.xml")
    print("- queue_fixed_baseline.xml")


if __name__ == "__main__":
    main()