from pathlib import Path
import xml.etree.ElementTree as ET

NET_FILE = "lumumba_corridor_serre.net.xml"
OUTPUT_FILE = "lumumba_kimbangu_realistic.trips.xml"

# Edges utilisés pour la simulation centrée sur Lumumba/Kimbangu
EDGES = {
    "lumumba_sud_to_carrefour": "-52253705#10",
    "carrefour_to_ruwe": "-52253705#9",
    "ruwe_to_carrefour": "52253705#8",
    "carrefour_to_lumumba_sud": "52253705#10",
    "kimbangu_to_carrefour": "-260737846#2",
    "industrielle_to_carrefour": "458753131#2",
    "carrefour_to_industrielle": "-458753131#2",
}

# Données de travail reconstituées à partir des comptages terrain.
# Simulation d'une heure de pointe : 0 à 3600 secondes.
FLOWS = [
    # Flux principal Lumumba -> Ruwe
    ("f1_car", "car", EDGES["lumumba_sud_to_carrefour"], EDGES["carrefour_to_ruwe"], 650),
    ("f1_taxi", "taxi", EDGES["lumumba_sud_to_carrefour"], EDGES["carrefour_to_ruwe"], 400),
    ("f1_hiace", "hiace", EDGES["lumumba_sud_to_carrefour"], EDGES["carrefour_to_ruwe"], 550),
    ("f1_moto", "motorcycle", EDGES["lumumba_sud_to_carrefour"], EDGES["carrefour_to_ruwe"], 200),

    # Flux Ruwe -> Lumumba
    ("f2_car", "car", EDGES["ruwe_to_carrefour"], EDGES["carrefour_to_lumumba_sud"], 500),
    ("f2_taxi", "taxi", EDGES["ruwe_to_carrefour"], EDGES["carrefour_to_lumumba_sud"], 350),
    ("f2_hiace", "hiace", EDGES["ruwe_to_carrefour"], EDGES["carrefour_to_lumumba_sud"], 400),
    ("f2_moto", "motorcycle", EDGES["ruwe_to_carrefour"], EDGES["carrefour_to_lumumba_sud"], 150),

    # Flux Kimbangu -> Industrielle
    ("f3_car", "car", EDGES["kimbangu_to_carrefour"], EDGES["carrefour_to_industrielle"], 250),
    ("f3_taxi", "taxi", EDGES["kimbangu_to_carrefour"], EDGES["carrefour_to_industrielle"], 180),
    ("f3_hiace", "hiace", EDGES["kimbangu_to_carrefour"], EDGES["carrefour_to_industrielle"], 220),
    ("f3_moto", "motorcycle", EDGES["kimbangu_to_carrefour"], EDGES["carrefour_to_industrielle"], 50),

    # Flux Industrielle -> Lumumba/Ruwe
    ("f4_car", "car", EDGES["industrielle_to_carrefour"], EDGES["carrefour_to_ruwe"], 230),
    ("f4_taxi", "taxi", EDGES["industrielle_to_carrefour"], EDGES["carrefour_to_ruwe"], 150),
    ("f4_hiace", "hiace", EDGES["industrielle_to_carrefour"], EDGES["carrefour_to_ruwe"], 170),
    ("f4_moto", "motorcycle", EDGES["industrielle_to_carrefour"], EDGES["carrefour_to_ruwe"], 50),
]

def edge_exists(root, edge_id):
    return root.find(f".//edge[@id='{edge_id}']") is not None

def main():
    net_path = Path(NET_FILE)

    if not net_path.exists():
        raise FileNotFoundError(f"Fichier réseau introuvable : {NET_FILE}")

    tree = ET.parse(NET_FILE)
    root = tree.getroot()

    missing_edges = []
    for edge_id in set(EDGES.values()):
        if not edge_exists(root, edge_id):
            missing_edges.append(edge_id)

    if missing_edges:
        print("ATTENTION : certains edges sont introuvables dans le réseau :")
        for edge_id in missing_edges:
            print(f" - {edge_id}")
        print("Le fichier sera généré, mais duarouter peut signaler des erreurs.")
        print()

    xml = """<?xml version="1.0" encoding="UTF-8"?>

<routes>

    <!-- Types de véhicules adaptés au trafic urbain observé à Lubumbashi -->
    <vType id="car" vClass="passenger" accel="2.6" decel="4.5" sigma="0.5" length="5.0" maxSpeed="16.67"/>
    <vType id="taxi" vClass="taxi" accel="2.4" decel="4.5" sigma="0.6" length="5.0" maxSpeed="15.00"/>
    <vType id="hiace" vClass="bus" accel="1.8" decel="4.0" sigma="0.7" length="6.5" maxSpeed="13.89"/>
    <vType id="bus" vClass="bus" accel="1.4" decel="3.8" sigma="0.7" length="11.0" maxSpeed="12.50"/>
    <vType id="truck" vClass="truck" accel="1.2" decel="3.5" sigma="0.8" length="12.0" maxSpeed="11.11"/>
    <vType id="motorcycle" vClass="motorcycle" accel="3.0" decel="5.0" sigma="0.8" length="2.0" maxSpeed="16.67"/>

"""

    for flow_id, veh_type, from_edge, to_edge, number in FLOWS:
        xml += f'    <flow id="{flow_id}" type="{veh_type}" from="{from_edge}" to="{to_edge}" begin="0" end="3600" number="{number}" departLane="best"/>\n'

    xml += "\n</routes>\n"

    Path(OUTPUT_FILE).write_text(xml, encoding="utf-8")

    print(f"Fichier généré : {OUTPUT_FILE}")
    print("Nombre total de véhicules prévus :", sum(flow[4] for flow in FLOWS))
    print("Étape suivante : convertir les trips en routes avec duarouter.")

if __name__ == "__main__":
    main()