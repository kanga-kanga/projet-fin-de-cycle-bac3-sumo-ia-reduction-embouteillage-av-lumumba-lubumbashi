import xml.etree.ElementTree as ET
from pathlib import Path


def read_tripinfo(file_path):
    path = Path(file_path)

    if not path.exists():
        print(f"Fichier introuvable : {file_path}")
        return None

    tree = ET.parse(path)
    root = tree.getroot()

    durations = []
    waiting_times = []
    time_losses = []

    for trip in root.findall("tripinfo"):
        durations.append(float(trip.attrib.get("duration", 0)))
        waiting_times.append(float(trip.attrib.get("waitingTime", 0)))
        time_losses.append(float(trip.attrib.get("timeLoss", 0)))

    if not durations:
        return None

    return {
        "vehicles": len(durations),
        "avg_duration": sum(durations) / len(durations),
        "avg_waiting_time": sum(waiting_times) / len(waiting_times),
        "avg_time_loss": sum(time_losses) / len(time_losses),
    }


def percent_gain(old, new):
    if old == 0:
        return 0
    return ((old - new) / old) * 100


fixed = read_tripinfo("tripinfo_fixed.xml")
adaptive = read_tripinfo("tripinfo_adaptive.xml")

if fixed is None:
    print("Impossible de lire tripinfo_fixed.xml")
    exit()

if adaptive is None:
    print("Impossible de lire tripinfo_adaptive.xml")
    exit()

print("\n=== COMPARAISON FEUX FIXES VS FEUX ADAPTATIFS ===\n")

print(f"Véhicules simulés - Feux fixes      : {fixed['vehicles']}")
print(f"Véhicules simulés - Feux adaptatifs : {adaptive['vehicles']}")

print("\n--- Durée moyenne de trajet ---")
print(f"Feux fixes      : {fixed['avg_duration']:.2f} s")
print(f"Feux adaptatifs : {adaptive['avg_duration']:.2f} s")
print(f"Gain            : {percent_gain(fixed['avg_duration'], adaptive['avg_duration']):.2f} %")

print("\n--- Temps moyen d'attente ---")
print(f"Feux fixes      : {fixed['avg_waiting_time']:.2f} s")
print(f"Feux adaptatifs : {adaptive['avg_waiting_time']:.2f} s")
print(f"Gain            : {percent_gain(fixed['avg_waiting_time'], adaptive['avg_waiting_time']):.2f} %")

print("\n--- Perte de temps moyenne ---")
print(f"Feux fixes      : {fixed['avg_time_loss']:.2f} s")
print(f"Feux adaptatifs : {adaptive['avg_time_loss']:.2f} s")
print(f"Gain            : {percent_gain(fixed['avg_time_loss'], adaptive['avg_time_loss']):.2f} %")