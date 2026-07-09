from flask import Flask, request, jsonify
from datetime import datetime

app = Flask(__name__)

AGENT_NAME = "Agent_voisin_Ruwe_Kiwele"


def analyser_message(data):
    """
    Analyse le message reçu depuis l'agent Lumumba/Kimbangu.
    L'objectif est de préparer la réponse du carrefour voisin.
    """

    axe_prioritaire = data.get("priority_axis")
    vehicules_attendus = data.get("outgoing_to_neighbor", 0)
    score_prioritaire = data.get("priority_score", 0)

    if vehicules_attendus >= 20 or score_prioritaire >= 80:
        decision = "preparer_phase_verte"
        commentaire = (
            "Un flux important est attendu depuis le carrefour précédent. "
            "L'agent voisin prépare une phase verte pour faciliter l'écoulement."
        )
    elif vehicules_attendus >= 10:
        decision = "surveiller_flux"
        commentaire = (
            "Un flux moyen est attendu. L'agent voisin garde l'information "
            "et pourra ajuster son prochain cycle."
        )
    else:
        decision = "maintenir_plan_actuel"
        commentaire = (
            "Le flux attendu reste faible. L'agent voisin maintient son plan actuel."
        )

    return {
        "receiver": AGENT_NAME,
        "received_from": data.get("sender"),
        "junction_source": data.get("junction_id"),
        "priority_axis_received": axe_prioritaire,
        "expected_vehicles": vehicules_attendus,
        "decision": decision,
        "commentaire": commentaire,
        "received_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }


@app.route("/receive_state", methods=["POST"])
def receive_state():
    data = request.get_json()

    if not data:
        return jsonify({
            "status": "error",
            "message": "Aucune donnée reçue."
        }), 400

    response = analyser_message(data)

    print("\n=== MESSAGE REÇU PAR L'AGENT VOISIN ===")
    print(f"Source              : {data.get('sender')}")
    print(f"Carrefour source    : {data.get('junction_id')}")
    print(f"Axe prioritaire     : {data.get('priority_axis')}")
    print(f"Score prioritaire   : {data.get('priority_score')}")
    print(f"Véhicules attendus  : {data.get('outgoing_to_neighbor')}")
    print(f"Décision locale     : {response['decision']}")
    print("========================================")

    return jsonify(response), 200


@app.route("/", methods=["GET"])
def home():
    return jsonify({
        "agent": AGENT_NAME,
        "status": "running",
        "message": "Agent voisin prêt à recevoir les états de trafic."
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5002, debug=False)