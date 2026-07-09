import xml.etree.ElementTree as ET

NET_FILE = "lumumba_corridor_serre.net.xml"

EDGES_TO_CHECK = [
    "458753131#2",
    "52253705#8",
    "-52253705#9",
    "260737846#2"
]

tree = ET.parse(NET_FILE)
root = tree.getroot()

for edge_id in EDGES_TO_CHECK:
    edge = root.find(f".//edge[@id='{edge_id}']")

    if edge is None:
        print(f"[INTROUVABLE] {edge_id}")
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