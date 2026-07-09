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

MIN_GREEN = 25
MAX_GREEN = 65
YELLOW_DURATION = 6

AVG_VEHICLE_LENGTH = 6.43
SWITCH_MARGIN = 1.15


def get_lane_waiting_time(lane_id):
    total = 0.0
    for veh_id in traci.lane.getLastStepVehicleIDs(lane_id):
        total += traci.vehicle.getWaitingTime(veh_id)
    return total


def get_lanes_state(lanes):
    halted = 0
    vehicles = 0
    waiting = 0.0

    for lane_id in lanes:
        halted += traci.lane.getLastStepHaltingNumber(lane_id)
        vehicles += traci.lane.getLastStepVehicleNumber(lane_id)
        waiting += get_lane_waiting_time(lane_id)

    queue_m = halted * AVG_VEHICLE_LENGTH

    return {
        "vehicles": vehicles,
        "halted": halted,
        "waiting": waiting,
        "queue_m": queue_m,
    }


def compute_score(state):
    return (
        state["halted"] * 3.5
        + state["vehicles"] * 1.0
        + state["waiting"] * 0.015
        + state["queue_m"] * 0.08
    )


def get_green_lanes_by_phase():
    """
    Détecte automatiquement quelles voies sont servies par chaque phase verte.
    Cela évite les erreurs d'inversion entre Lumumba et Kimbangu.
    """
    logics = traci.trafficlight.getAllProgramLogics(TLS_ID)
    logic = logics[0]
    controlled_links = traci.trafficlight.getControlledLinks(TLS_ID)

    phase_lanes = {}

    for phase_index, phase in enumerate(logic.phases):
        state = phase.state

        # On ignore les phases jaunes
        if "y" in state.lower():
            continue

        served_lanes = set()

        for i, signal_state in enumerate(state):
            if signal_state in ["G", "g"]:
                if i < len(controlled_links):
                    links = controlled_links[i]

                    for link in links:
                        if len(link) > 0:
                            in_lane = link[0]
                            served_lanes.add(in_lane)

        if served_lanes:
            phase_lanes[phase_index] = sorted(served_lanes)

    return phase_lanes


def yellow_after_phase(phase):
    """
    Dans notre programme SUMO observé :
    phase 0 -> phase 1
    phase 2 -> phase 3
    """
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
        "--tripinfo-output", "tripinfo_adaptive_v3.xml",
        "--summary-output", "summary_adaptive_v3.xml",
        "--queue-output", "queue_adaptive_v3.xml",
    ]

    traci.start(sumo_cmd)

    phase_lanes = get_green_lanes_by_phase()

    print("Phases vertes détectées automatiquement :")
    for phase, lanes in phase_lanes.items():
        print(f"Phase {phase} : {lanes}")

    green_phases = list(phase_lanes.keys())

    if not green_phases:
        traci.close()
        sys.exit("Aucune phase verte détectée.")

    current_phase = green_phases[0]
    traci.trafficlight.setPhase(TLS_ID, current_phase)

    green_time = 0

    with open("adaptive_log_lumumba_v3.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "time",
            "current_phase",
            "best_phase",
            "current_score",
            "best_score",
            "decision"
        ])

        while traci.simulation.getTime() < SIMULATION_END and traci.simulation.getMinExpectedNumber() > 0:
            traci.simulationStep()
            green_time += 1

            scores = {}

            for phase, lanes in phase_lanes.items():
                state = get_lanes_state(lanes)
                scores[phase] = compute_score(state)

            best_phase = max(scores, key=scores.get)
            current_score = scores.get(current_phase, 0)
            best_score = scores.get(best_phase, 0)

            decision = "maintien"

            if green_time >= MIN_GREEN:
                if best_phase != current_phase and best_score > current_score * SWITCH_MARGIN:
                    current_phase = switch_phase(current_phase, best_phase)
                    green_time = 0
                    decision = "changement_score"

                elif green_time >= MAX_GREEN and best_phase != current_phase:
                    current_phase = switch_phase(current_phase, best_phase)
                    green_time = 0
                    decision = "changement_max_green"

            writer.writerow([
                int(traci.simulation.getTime()),
                current_phase,
                best_phase,
                round(current_score, 2),
                round(best_score, 2),
                decision
            ])

    traci.close()

    print("Simulation adaptative V3 terminée.")
    print("Fichiers générés :")
    print("- tripinfo_adaptive_v3.xml")
    print("- summary_adaptive_v3.xml")
    print("- queue_adaptive_v3.xml")
    print("- adaptive_log_lumumba_v3.csv")


if __name__ == "__main__":
    main()