import os
import sys
import csv

# Vérification de SUMO_HOME
if "SUMO_HOME" not in os.environ:
    sys.exit("Erreur : la variable SUMO_HOME n'est pas définie.")

tools = os.path.join(os.environ["SUMO_HOME"], "tools")
sys.path.append(tools)

import traci


# ===============================
# CONFIGURATION GENERALE
# ===============================

SUMO_BINARY = "sumo-gui"
SUMO_CONFIG = "lumumba_kimbangu_adaptive.sumocfg"

TLS_ID = "435375384"

# Phases observées dans SUMO :
# phase 0 : vert pour un axe
# phase 1 : orange correspondant
# phase 2 : vert pour l'autre axe
# phase 3 : orange correspondant
#
# Si tu remarques que l'axe Lumumba et l'axe Kimbangu sont inversés dans SUMO,
# il suffit d'échanger PHASE_LUMUMBA et PHASE_KIMBANGU.
PHASE_KIMBANGU = 0
YELLOW_KIMBANGU = 1

PHASE_LUMUMBA = 2
YELLOW_LUMUMBA = 3

MIN_GREEN = 15
MAX_GREEN = 60
YELLOW_DURATION = 6
SIMULATION_END = 3600

AVG_VEHICLE_LENGTH = 6.43


# ===============================
# VOIES D'ENTREE DU CARREFOUR
# ===============================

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


# ===============================
# FONCTIONS DE MESURE DU TRAFIC
# ===============================

def get_lane_waiting_time(lane_id):
    """
    Calcule le temps d'attente cumulé des véhicules présents sur une voie.
    """
    total_waiting_time = 0.0
    vehicle_ids = traci.lane.getLastStepVehicleIDs(lane_id)

    for veh_id in vehicle_ids:
        total_waiting_time += traci.vehicle.getWaitingTime(veh_id)

    return total_waiting_time


def get_axis_state(lanes):
    """
    Retourne l'état de trafic d'un axe :
    - nombre de véhicules arrêtés ;
    - temps d'attente cumulé ;
    - longueur estimée de la file.
    """
    halted_vehicles = 0
    waiting_time = 0.0

    for lane_id in lanes:
        halted_vehicles += traci.lane.getLastStepHaltingNumber(lane_id)
        waiting_time += get_lane_waiting_time(lane_id)

    queue_length = halted_vehicles * AVG_VEHICLE_LENGTH

    return {
        "halted": halted_vehicles,
        "waiting_time": waiting_time,
        "queue_length": queue_length,
    }


def compute_score(axis_state):
    """
    Score inspiré de la logique SURTRAC simplifiée.

    Score = véhicules en attente + temps d'attente cumulé + pondération de la file

    Les coefficients sont volontairement simples afin de garder un modèle explicable
    dans un TFC de bachelier.
    """
    halted_score = axis_state["halted"] * 2.0
    waiting_score = axis_state["waiting_time"] * 0.05
    queue_score = axis_state["queue_length"] * 0.10

    return halted_score + waiting_score + queue_score


def switch_phase(current_phase, target_phase):
    """
    Change de phase en respectant une phase orange.
    """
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


# ===============================
# SIMULATION PRINCIPALE
# ===============================

def main():
    sumo_cmd = [
        SUMO_BINARY,
        "-c", SUMO_CONFIG,
        "--delay", "60",
        "--start"
    ]

    traci.start(sumo_cmd)

    current_phase = PHASE_LUMUMBA
    traci.trafficlight.setPhase(TLS_ID, current_phase)

    green_time = 0

    with open("adaptive_log_lumumba.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "time",
            "phase",
            "lumumba_halted",
            "lumumba_waiting_time",
            "lumumba_queue_m",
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

            decision = "keep_current_phase"

            if green_time >= MIN_GREEN:
                if score_lumumba > score_kimbangu:
                    target_phase = PHASE_LUMUMBA
                    decision = "priority_lumumba"
                else:
                    target_phase = PHASE_KIMBANGU
                    decision = "priority_kimbangu"

                if target_phase != current_phase or green_time >= MAX_GREEN:
                    current_phase = switch_phase(current_phase, target_phase)
                    green_time = 0

            writer.writerow([
                step,
                current_phase,
                lumumba_state["halted"],
                round(lumumba_state["waiting_time"], 2),
                round(lumumba_state["queue_length"], 2),
                kimbangu_state["halted"],
                round(kimbangu_state["waiting_time"], 2),
                round(kimbangu_state["queue_length"], 2),
                round(score_lumumba, 2),
                round(score_kimbangu, 2),
                decision
            ])

    traci.close()

    print("Simulation adaptative terminée.")
    print("Fichiers générés :")
    print("- tripinfo_adaptive.xml")
    print("- summary_adaptive.xml")
    print("- queue_adaptive.xml")
    print("- adaptive_log_lumumba.csv")


if __name__ == "__main__":
    main()