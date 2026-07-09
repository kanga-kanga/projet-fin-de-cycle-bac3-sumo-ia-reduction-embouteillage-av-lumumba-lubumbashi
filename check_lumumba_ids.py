import xml.etree.ElementTree as ET

NET_FILE = "lumumba_kimbangu_tls.net.xml"

EDGES_TO_CHECK = [
    "-52253705#10",
    "-52253705#9",
    "-260737846#2",
    "-458753131#2"
]

JUNCTION_TO_CHECK = "435375384"

tree = ET.parse(NET_FILE)
root = tree.getroot()

print("=== VERIFICATION DES ROUTES ===")

for edge_id in EDGES_TO_CHECK:
    edge = root.find(f".//edge[@id='{edge_id}']")

    if edge is None:
        print(f"[ERREUR] Edge introuvable : {edge_id}")
        continue

    print(f"\nEdge : {edge_id}")
    print(f"  from : {edge.attrib.get('from')}")
    print(f"  to   : {edge.attrib.get('to')}")

    lanes = edge.findall("lane")
    print(f"  nombre de voies : {len(lanes)}")

    for lane in lanes:
        print(f"    lane id : {lane.attrib.get('id')}")
        print(f"    longueur : {lane.attrib.get('length')} m")
        print(f"    vitesse : {lane.attrib.get('speed')} m/s")

print("\n=== VERIFICATION DU CARREFOUR ===")

junction = root.find(f".//junction[@id='{JUNCTION_TO_CHECK}']")

if junction is None:
    print(f"[ERREUR] Junction introuvable : {JUNCTION_TO_CHECK}")
else:
    print(f"Junction : {JUNCTION_TO_CHECK}")
    print(f"  type : {junction.attrib.get('type')}")
    print(f"  voies entrantes : {junction.attrib.get('incLanes')}")
    print(f"  voies internes  : {junction.attrib.get('intLanes')}")

print("\n=== VERIFICATION DES FEUX ===")

tls_found = []

for tl_logic in root.findall("tlLogic"):
    tls_id = tl_logic.attrib.get("id")
    tls_found.append(tls_id)

    print(f"\nFeu trouvé : {tls_id}")
    print(f"  type : {tl_logic.attrib.get('type')}")
    print(f"  programID : {tl_logic.attrib.get('programID')}")

    phases = tl_logic.findall("phase")
    print(f"  nombre de phases : {len(phases)}")

    for i, phase in enumerate(phases):
        print(f"    phase {i} : duration={phase.attrib.get('duration')} state={phase.attrib.get('state')}")

if not tls_found:
    print("Aucun feu tricolore trouvé dans le réseau.")