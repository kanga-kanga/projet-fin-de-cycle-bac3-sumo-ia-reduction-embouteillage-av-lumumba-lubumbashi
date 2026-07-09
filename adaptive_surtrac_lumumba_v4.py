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

MIN_GREEN = 20
MAX_GREEN = 80
YELLOW_DURATION = 6

AVG_VEHICLE_LENGTH = 6.43
SWITCH_MARGIN = 1.10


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


def get_lane_waiting_time(lane_id):
    total = 0.0

    for veh_id in traci.lane.getLastStepVehicleIDs(lane_id):
        total += traci.vehicle.getWaitingTime(veh_id)

    return total


def get_phase_state(lanes):
    halted = 0
    vehicles = 0
    waiting = 0.0

    for lane_id in lanes:
        halted += traci.lane.getLastStepHaltingNumber(lane_id)
        vehicles += traci.lane.getLastStepVehicleNumber(lane_id)
        waiting += get_lane_waiting_time(lane_id)

    queue_m = halted * AVG_VEHICLE_LENGTH

    return {
        "halted": halted,
        "vehicles": vehicles,
        "waiting": waiting,
        "queue_m": queue_m
    }


def compute_score(state):
    """
    Score V4 orienté réduction des files.
    La file d'attente devient l'élément dominant de décision.
    """
    return (
        state["queue_m"] * 1.20
        + state["halted"] * 4.00
        + state["vehicles"] * 0.80
        + state["waiting"] * 0.015
    )


def yellow_after_phase(phase):
    if phase == 0:
        return 1
    if phase == 2:
        return 3
    return phase


def switch_phase(current_phase, target_phase):
    if current_phase == target_phase:
        return current_phase

    yellow_phase = yellow_after_phase(current_phase)
    traci.trafficlight.setPhase(TLS_ID, yellow_phase)

    for _ in range(YELLOW_DURATION):
        if traci.simulation.getMinExpectedNumber() <= 0:
            return target_phase
        traci.simulationStep()

    traci.trafficlight.setPhase(TLS_ID, target_phase)
    return target_phase


def main():
    sumo_cmd = [
        SUMO_BINARY,
        "-c", SUMO_CONFIG,
        "--end", str(SIMULATION_END),
        "--tripinfo-output", "tripinfo_adaptive_v4.xml",
        "--summary-output", "summary_adaptive_v4.xml",
        "--queue-output", "queue_adaptive_v4.xml",
    ]

    traci.start(sumo_cmd)

    phase_lanes = get_green_lanes_by_phase()

    print("Phases vertes détectées automatiquement :")
    for phase, lanes in phase_lanes.items():
        print(f"Phase {phase} : {lanes}")

    green_phases = sorted(list(phase_lanes.keys()))

    if not green_phases:
        traci.close()
        sys.exit("Aucune phase verte détectée.")

    current_phase = green_phases[0]
    traci.trafficlight.setPhase(TLS_ID, current_phase)

    green_time = 0

    with open("queue_log_adaptive_v4.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)

        writer.writerow([
            "time",
            "current_phase",
            "best_phase",
            "phase_0_queue_m",
            "phase_2_queue_m",
            "total_queue_m",
            "max_queue_m",
            "score_phase_0",
            "score_phase_2",
            "decision"
        ])

        while traci.simulation.getTime() < SIMULATION_END and traci.simulation.getMinExpectedNumber() > 0:
            traci.simulationStep()
            green_time += 1

            states = {}
            scores = {}

            for phase in green_phases:
                states[phase] = get_phase_state(phase_lanes[phase])
                scores[phase] = compute_score(states[phase])

            best_phase = max(scores, key=scores.get)

            current_score = scores[current_phase]
            best_score = scores[best_phase]

            current_queue = states[current_phase]["queue_m"]
            best_queue = states[best_phase]["queue_m"]

            decision = "maintien"

            if green_time >= MIN_GREEN:
                # Changement si une autre phase accumule une file clairement plus grande
                if best_phase != current_phase and best_score > current_score * SWITCH_MARGIN:
                    current_phase = switch_phase(current_phase, best_phase)
                    green_time = 0
                    decision = "changement_file_prioritaire"

                # Changement si le temps vert maximal est atteint
                elif green_time >= MAX_GREEN and best_phase != current_phase and best_queue > 0:
                    current_phase = switch_phase(current_phase, best_phase)
                    green_time = 0
                    decision = "changement_max_green"

                # Changement rapide si la phase actuelle n'a presque plus de file
                elif best_phase != current_phase and current_queue < 10 and best_queue > 25:
                    current_phase = switch_phase(current_phase, best_phase)
                    green_time = 0
                    decision = "changement_file_residuelle_faible"

            phase_0_queue = states.get(0, {"queue_m": 0})["queue_m"]
            phase_2_queue = states.get(2, {"queue_m": 0})["queue_m"]

            total_queue = phase_0_queue + phase_2_queue
            max_queue = max(phase_0_queue, phase_2_queue)

            writer.writerow([
                int(traci.simulation.getTime()),
                current_phase,
                best_phase,
                round(phase_0_queue, 2),
                round(phase_2_queue, 2),
                round(total_queue, 2),
                round(max_queue, 2),
                round(scores.get(0, 0), 2),
                round(scores.get(2, 0), 2),
                decision
            ])

    traci.close()

    print("Simulation adaptative V4 terminée.")
    print("Fichiers générés :")
    print("- tripinfo_adaptive_v4.xml")
    print("- queue_log_adaptive_v4.csv")


if __name__ == "__main__":
    main()