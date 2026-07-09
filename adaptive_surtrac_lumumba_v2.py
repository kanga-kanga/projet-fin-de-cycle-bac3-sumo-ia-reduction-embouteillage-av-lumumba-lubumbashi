import os
import sys
import csv

if "SUMO_HOME" not in os.environ:
    sys.exit("Erreur : la variable SUMO_HOME n'est pas définie.")

tools = os.path.join(os.environ["SUMO_HOME"], "tools")
sys.path.append(tools)

import traci


SUMO_BINARY = "sumo"
SUMO_CONFIG = "lumumba_kimbangu_adaptive.sumocfg"

TLS_ID = "435375384"

# D'après le programme observé dans SUMO :
# phase 0 : vert pour un axe
# phase 1 : orange
# phase 2 : vert pour l'autre axe
# phase 3 : orange
PHASE_KIMBANGU = 2
YELLOW_KIMBANGU = 3

PHASE_LUMUMBA = 0
YELLOW_LUMUMBA = 1

MIN_GREEN = 25
MAX_GREEN = 55
YELLOW_DURATION = 6
SIMULATION_END = 7200

AVG_VEHICLE_LENGTH = 6.43
SWITCH_MARGIN = 1.20


LUMUMBA_LANES = [
    "-52253705#10_0",
    "-52253705#10_1",
    "52253705#8_0",
    "52253705#8_1",
]

KIMBANGU_LANES = [
    "-260737846#2_0",
    "458753131#2_0",
]


def get_lane_waiting_time(lane_id):
    total_waiting_time = 0.0
    vehicle_ids = traci.lane.getLastStepVehicleIDs(lane_id)

    for veh_id in vehicle_ids:
        total_waiting_time += traci.vehicle.getWaitingTime(veh_id)

    return total_waiting_time


def get_axis_state(lanes):
    halted = 0
    waiting_time = 0.0
    vehicle_number = 0

    for lane_id in lanes:
        halted += traci.lane.getLastStepHaltingNumber(lane_id)
        waiting_time += get_lane_waiting_time(lane_id)
        vehicle_number += traci.lane.getLastStepVehicleNumber(lane_id)

    queue_length = halted * AVG_VEHICLE_LENGTH

    return {
        "halted": halted,
        "vehicles": vehicle_number,
        "waiting_time": waiting_time,
        "queue_length": queue_length,
    }


def compute_score(axis_state):
    """
    Score adaptatif simplifié inspiré de SURTRAC.

    La version 2 limite l'effet excessif du temps d'attente cumulé
    et donne plus d'importance au nombre de véhicules arrêtés.
    """
    halted_score = axis_state["halted"] * 3.0
    vehicle_score = axis_state["vehicles"] * 1.0
    waiting_score = axis_state["waiting_time"] * 0.02
    queue_score = axis_state["queue_length"] * 0.08

    return halted_score + vehicle_score + waiting_score + queue_score


def get_axis_from_phase(phase):
    if phase == PHASE_LUMUMBA:
        return "lumumba"
    if phase == PHASE_KIMBANGU:
        return "kimbangu"
    return "unknown"


def change_to_phase(current_phase, target_phase):
    if current_phase == target_phase:
        return current_phase

    if current_phase == PHASE_LUMUMBA:
        traci.trafficlight.setPhase(TLS_ID, YELLOW_LUMUMBA)
    elif current_phase == PHASE_KIMBANGU:
        traci.trafficlight.setPhase(TLS_ID, YELLOW_KIMBANGU)

    for _ in range(YELLOW_DURATION):
        traci.simulationStep()

    traci.trafficlight.setPhase(TLS_ID, target_phase)
    return target_phase


def main():
    sumo_cmd = [
        SUMO_BINARY,
        "-c", SUMO_CONFIG,
        "--end", "7200",
        "--tripinfo-output", "tripinfo_adaptive_long.xml",
        "--summary-output", "summary_adaptive_long.xml",
        "--queue-output", "queue_adaptive_long.xml",
    ]

    traci.start(sumo_cmd)

    current_phase = PHASE_LUMUMBA
    traci.trafficlight.setPhase(TLS_ID, current_phase)

    green_time = 0

    with open("adaptive_log_lumumba_v2.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)

        writer.writerow([
            "time",
            "phase",
            "axis_green",
            "lumumba_vehicles",
            "lumumba_halted",
            "lumumba_waiting_time",
            "lumumba_queue_m",
            "kimbangu_vehicles",
            "kimbangu_halted",
            "kimbangu_waiting_time",
            "kimbangu_queue_m",
            "score_lumumba",
            "score_kimbangu",
            "decision"
        ])

        step = 0

        while step < SIMULATION_END and traci.simulation.getMinExpectedNumber() > 0:
            traci.simulationStep()
            step = int(traci.simulation.getTime())
            green_time += 1

            lumumba_state = get_axis_state(LUMUMBA_LANES)
            kimbangu_state = get_axis_state(KIMBANGU_LANES)

            score_lumumba = compute_score(lumumba_state)
            score_kimbangu = compute_score(kimbangu_state)

            current_axis = get_axis_from_phase(current_phase)
            decision = "maintien_phase"

            if current_axis == "lumumba":
                current_score = score_lumumba
                other_score = score_kimbangu
                other_halted = kimbangu_state["halted"]
                target_phase = PHASE_KIMBANGU
                target_name = "kimbangu"
            else:
                current_score = score_kimbangu
                other_score = score_lumumba
                other_halted = lumumba_state["halted"]
                target_phase = PHASE_LUMUMBA
                target_name = "lumumba"

            if green_time >= MIN_GREEN:
                # Cas 1 : l'autre axe est beaucoup plus chargé
                if other_halted > 0 and other_score > current_score * SWITCH_MARGIN:
                    current_phase = change_to_phase(current_phase, target_phase)
                    green_time = 0
                    decision = f"changement_priorite_{target_name}"

                # Cas 2 : le temps vert maximal est atteint
                elif green_time >= MAX_GREEN and other_halted > 0:
                    current_phase = change_to_phase(current_phase, target_phase)
                    green_time = 0
                    decision = f"changement_max_green_{target_name}"

            writer.writerow([
                step,
                current_phase,
                get_axis_from_phase(current_phase),
                lumumba_state["vehicles"],
                lumumba_state["halted"],
                round(lumumba_state["waiting_time"], 2),
                round(lumumba_state["queue_length"], 2),
                kimbangu_state["vehicles"],
                kimbangu_state["halted"],
                round(kimbangu_state["waiting_time"], 2),
                round(kimbangu_state["queue_length"], 2),
                round(score_lumumba, 2),
                round(score_kimbangu, 2),
                decision
            ])

    traci.close()

    print("Simulation adaptative V2 terminée.")
    print("Fichiers générés :")
    print("- tripinfo_adaptive.xml")
    print("- summary_adaptive.xml")
    print("- queue_adaptive.xml")
    print("- adaptive_log_lumumba_v2.csv")


if __name__ == "__main__":
    main()