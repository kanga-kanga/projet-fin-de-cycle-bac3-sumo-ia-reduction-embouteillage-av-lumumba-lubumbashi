import os
import sys
import csv

if "SUMO_HOME" not in os.environ:
    sys.exit("Erreur : SUMO_HOME n'est pas défini.")

tools = os.path.join(os.environ["SUMO_HOME"], "tools")
sys.path.append(tools)

import traci


SUMO_BINARY = "sumo"
SUMO_CONFIG = "lumumba_kimbangu_adaptive.sumocfg"
TLS_ID = "435375384"

SIMULATION_END = 7200
AVG_VEHICLE_LENGTH = 6.43

PHASE_A_GREEN = 0
PHASE_A_YELLOW = 1
PHASE_B_GREEN = 2
PHASE_B_YELLOW = 3

GREEN_A = 70
YELLOW_A = 6
GREEN_B = 25
YELLOW_B = 6


def get_green_lanes_by_phase():
    logics = traci.trafficlight.getAllProgramLogics(TLS_ID)
    logic = logics[0]
    controlled_links = traci.trafficlight.getControlledLinks(TLS_ID)

    phase_lanes = {}

    for phase_index, phase in enumerate(logic.phases):
        state = phase.state

        if "y" in state.lower():
            continue

        served_lanes = set()

        for i, signal_state in enumerate(state):
            if signal_state in ["G", "g"]:
                if i < len(controlled_links):
                    for link in controlled_links[i]:
                        if len(link) > 0:
                            served_lanes.add(link[0])

        if served_lanes:
            phase_lanes[phase_index] = sorted(served_lanes)

    return phase_lanes


def get_queue_m(lanes):
    halted = 0

    for lane_id in lanes:
        halted += traci.lane.getLastStepHaltingNumber(lane_id)

    return halted * AVG_VEHICLE_LENGTH


def write_log(writer, phase_lanes, current_phase):
    time = int(traci.simulation.getTime())

    phase_0_queue = get_queue_m(phase_lanes.get(0, []))
    phase_2_queue = get_queue_m(phase_lanes.get(2, []))

    total_queue = phase_0_queue + phase_2_queue
    max_queue = max(phase_0_queue, phase_2_queue)

    writer.writerow([
        time,
        current_phase,
        round(phase_0_queue, 2),
        round(phase_2_queue, 2),
        round(total_queue, 2),
        round(max_queue, 2)
    ])


def run_phase(phase_id, duration, writer, phase_lanes):
    traci.trafficlight.setPhase(TLS_ID, phase_id)

    for _ in range(duration):
        if traci.simulation.getTime() >= SIMULATION_END:
            return False

        if traci.simulation.getMinExpectedNumber() <= 0:
            return False

        traci.simulationStep()
        write_log(writer, phase_lanes, phase_id)

    return True


def main():
    sumo_cmd = [
        SUMO_BINARY,
        "-c", SUMO_CONFIG,
        "--end", str(SIMULATION_END),
        "--tripinfo-output", "tripinfo_fixed_logged.xml",
        "--summary-output", "summary_fixed_logged.xml",
        "--queue-output", "queue_fixed_logged.xml",
    ]

    traci.start(sumo_cmd)

    phase_lanes = get_green_lanes_by_phase()

    print("Phases vertes détectées :")
    for phase, lanes in phase_lanes.items():
        print(f"Phase {phase} : {lanes}")

    with open("queue_log_fixed.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "time",
            "current_phase",
            "phase_0_queue_m",
            "phase_2_queue_m",
            "total_queue_m",
            "max_queue_m"
        ])

        while traci.simulation.getTime() < SIMULATION_END and traci.simulation.getMinExpectedNumber() > 0:
            if not run_phase(PHASE_A_GREEN, GREEN_A, writer, phase_lanes):
                break
            if not run_phase(PHASE_A_YELLOW, YELLOW_A, writer, phase_lanes):
                break
            if not run_phase(PHASE_B_GREEN, GREEN_B, writer, phase_lanes):
                break
            if not run_phase(PHASE_B_YELLOW, YELLOW_B, writer, phase_lanes):
                break

    traci.close()

    print("Simulation fixe avec journal des files terminée.")
    print("Fichiers générés :")
    print("- tripinfo_fixed_logged.xml")
    print("- queue_log_fixed.csv")


if __name__ == "__main__":
    main()