import time
import csv
import requests
from datetime import datetime


AGENT_NAME = "Agent_Lumumba_Kimbangu"
JUNCTION_ID = "435375384"

NEIGHBOR_URL = "http://127.0.0.1:5002/receive_state"

AVG_VEHICLE_LENGTH = 6.43


def calculer_score(vehicules, attente_cumulee, file_m):
    """
    Score simplifié inspiré de SURTRAC.

    Score = véhicules en attente + temps d'attente cumulé + pondération de la file.
    """

    score_vehicules = vehicules * 2.0
    score_attente = attente_cumulee * 0.05
    score_file = file_m * 0.10

    return score_vehicules + score_attente + score_file


def construire_etat_trafic(step):
    """
    Données de démonstration.
    Dans une version connectée à SUMO, ces valeurs viendraient directement de TraCI.
    Dans une version réelle, elles viendraient des caméras ou de YOLO.
    """

    scenarios = [
        {
            "lumumba_vehicles": 32,
            "lumumba_waiting": 420,
            "kimbangu_vehicles": 11,
            "kimbangu_waiting": 90
        },
        {
            "lumumba_vehicles": 18,
            "lumumba_waiting": 210,
            "kimbangu_vehicles": 25,
            "kimbangu_waiting": 310
        },
        {
            "lumumba_vehicles": 40,
            "lumumba_waiting": 520,
            "kimbangu_vehicles": 14,
            "kimbangu_waiting": 130
        },
        {
            "lumumba_vehicles": 15,
            "lumumba_waiting": 160,
            "kimbangu_vehicles": 29,
            "kimbangu_waiting": 400
        }
    ]

    data = scenarios[step % len(scenarios)]

    lumumba_queue_m = data["lumumba_vehicles"] * AVG_VEHICLE_LENGTH
    kimbangu_queue_m = data["kimbangu_vehicles"] * AVG_VEHICLE_LENGTH

    score_lumumba = calculer_score(
        data["lumumba_vehicles"],
        data["lumumba_waiting"],
        lumumba_queue_m
    )

    score_kimbangu = calculer_score(
        data["kimbangu_vehicles"],
        data["kimbangu_waiting"],
        kimbangu_queue_m
    )

    if score_lumumba >= score_kimbangu:
        priority_axis = "Lumumba"
        priority_score = score_lumumba
        outgoing_to_neighbor = min(data["lumumba_vehicles"], 25)
    else:
        priority_axis = "Kimbangu"
        priority_score = score_kimbangu
        outgoing_to_neighbor = min(data["kimbangu_vehicles"], 25)

    message = {
        "sender": AGENT_NAME,
        "junction_id": JUNCTION_ID,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "simulation_step": step,

        "lumumba": {
            "vehicles": data["lumumba_vehicles"],
            "waiting_time_s": data["lumumba_waiting"],
            "queue_m": round(lumumba_queue_m, 2),
            "score": round(score_lumumba, 2)
        },

        "kimbangu": {
            "vehicles": data["kimbangu_vehicles"],
            "waiting_time_s": data["kimbangu_waiting"],
            "queue_m": round(kimbangu_queue_m, 2),
            "score": round(score_kimbangu, 2)
        },

        "priority_axis": priority_axis,
        "priority_score": round(priority_score, 2),

        "outgoing_to_neighbor": outgoing_to_neighbor
    }

    return message


def envoyer_etat(message):
    try:
        response = requests.post(NEIGHBOR_URL, json=message, timeout=5)
        response.raise_for_status()
        return response.json()

    except requests.exceptions.RequestException as error:
        return {
            "status": "error",
            "message": str(error)
        }


def main():
    with open("communication_agents_log.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)

        writer.writerow([
            "step",
            "priority_axis",
            "priority_score",
            "outgoing_to_neighbor",
            "neighbor_decision"
        ])

        for step in range(1, 9):
            message = construire_etat_trafic(step)
            response = envoyer_etat(message)

            neighbor_decision = response.get("decision", "aucune_reponse")

            print("\n=== MESSAGE ENVOYÉ PAR L'AGENT LOCAL ===")
            print(f"Étape simulation      : {step}")
            print(f"Axe prioritaire       : {message['priority_axis']}")
            print(f"Score prioritaire     : {message['priority_score']}")
            print(f"Flux vers voisin      : {message['outgoing_to_neighbor']} véhicules")
            print(f"Réponse agent voisin  : {neighbor_decision}")
            print("========================================")

            writer.writerow([
                step,
                message["priority_axis"],
                message["priority_score"],
                message["outgoing_to_neighbor"],
                neighbor_decision
            ])

            time.sleep(2)

    print("\nCommunication terminée.")
    print("Fichier généré : communication_agents_log.csv")


if __name__ == "__main__":
    main()