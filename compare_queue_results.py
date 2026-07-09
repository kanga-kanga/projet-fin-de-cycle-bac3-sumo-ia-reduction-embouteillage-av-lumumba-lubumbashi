import xml.etree.ElementTree as ET
import csv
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
    depart_delays = []

    for trip in root.findall("tripinfo"):
        durations.append(float(trip.attrib.get("duration", 0)))
        waiting_times.append(float(trip.attrib.get("waitingTime", 0)))
        time_losses.append(float(trip.attrib.get("timeLoss", 0)))
        depart_delays.append(float(trip.attrib.get("departDelay", 0)))

    if not durations:
        return None

    return {
        "vehicles": len(durations),
        "avg_duration": sum(durations) / len(durations),
        "avg_waiting": sum(waiting_times) / len(waiting_times),
        "avg_timeloss": sum(time_losses) / len(time_losses),
        "avg_depart_delay": sum(depart_delays) / len(depart_delays),
    }


def read_queue_log(file_path):
    path = Path(file_path)

    if not path.exists():
        print(f"Fichier introuvable : {file_path}")
        return None

    total_queues = []
    max_queues = []

    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for row in reader:
            total_queues.append(float(row["total_queue_m"]))
            max_queues.append(float(row["max_queue_m"]))

    if not total_queues:
        return None

    return {
        "avg_total_queue": sum(total_queues) / len(total_queues),
        "max_total_queue": max(total_queues),
        "avg_max_queue": sum(max_queues) / len(max_queues),
        "max_queue": max(max_queues),
    }


def gain(old, new):
    if old == 0:
        return 0
    return ((old - new) / old) * 100


fixed_trip = read_tripinfo("tripinfo_fixed_logged.xml")
adaptive_trip = read_tripinfo("tripinfo_adaptive_v4.xml")

fixed_queue = read_queue_log("queue_log_fixed.csv")
adaptive_queue = read_queue_log("queue_log_adaptive_v4.csv")

if fixed_trip is None or adaptive_trip is None or fixed_queue is None or adaptive_queue is None:
    print("Comparaison impossible.")
    exit()

print("\n=== COMPARAISON AMELIOREE : FEUX FIXES VS ADAPTATIF V4 ===\n")

print(f"Véhicules arrivés - Feux fixes      : {fixed_trip['vehicles']}")
print(f"Véhicules arrivés - Feux adaptatifs : {adaptive_trip['vehicles']}")

print("\n--- Durée moyenne de trajet ---")
print(f"Feux fixes      : {fixed_trip['avg_duration']:.2f} s")
print(f"Feux adaptatifs : {adaptive_trip['avg_duration']:.2f} s")
print(f"Gain            : {gain(fixed_trip['avg_duration'], adaptive_trip['avg_duration']):.2f} %")

print("\n--- Temps moyen d'attente ---")
print(f"Feux fixes      : {fixed_trip['avg_waiting']:.2f} s")
print(f"Feux adaptatifs : {adaptive_trip['avg_waiting']:.2f} s")
print(f"Gain            : {gain(fixed_trip['avg_waiting'], adaptive_trip['avg_waiting']):.2f} %")

print("\n--- Perte de temps moyenne ---")
print(f"Feux fixes      : {fixed_trip['avg_timeloss']:.2f} s")
print(f"Feux adaptatifs : {adaptive_trip['avg_timeloss']:.2f} s")
print(f"Gain            : {gain(fixed_trip['avg_timeloss'], adaptive_trip['avg_timeloss']):.2f} %")

print("\n--- Retard moyen au départ ---")
print(f"Feux fixes      : {fixed_trip['avg_depart_delay']:.2f} s")
print(f"Feux adaptatifs : {adaptive_trip['avg_depart_delay']:.2f} s")
print(f"Gain            : {gain(fixed_trip['avg_depart_delay'], adaptive_trip['avg_depart_delay']):.2f} %")

print("\n--- File totale moyenne ---")
print(f"Feux fixes      : {fixed_queue['avg_total_queue']:.2f} m")
print(f"Feux adaptatifs : {adaptive_queue['avg_total_queue']:.2f} m")
print(f"Gain            : {gain(fixed_queue['avg_total_queue'], adaptive_queue['avg_total_queue']):.2f} %")

print("\n--- File maximale moyenne par phase ---")
print(f"Feux fixes      : {fixed_queue['avg_max_queue']:.2f} m")
print(f"Feux adaptatifs : {adaptive_queue['avg_max_queue']:.2f} m")
print(f"Gain            : {gain(fixed_queue['avg_max_queue'], adaptive_queue['avg_max_queue']):.2f} %")

print("\n--- File maximale observée ---")
print(f"Feux fixes      : {fixed_queue['max_queue']:.2f} m")
print(f"Feux adaptatifs : {adaptive_queue['max_queue']:.2f} m")
print(f"Gain            : {gain(fixed_queue['max_queue'], adaptive_queue['max_queue']):.2f} %")