import argparse
import json
from pathlib import Path

import cv2
from ultralytics import YOLO


# Classes COCO utiles pour le trafic routier
TARGET_CLASSES = {
    "car": "voiture",
    "motorcycle": "moto",
    "bus": "bus_hiace",
    "truck": "camion"
}


def detect_vehicles(model, image, conf_threshold=0.35):
    results = model(image, conf=conf_threshold, verbose=False)

    counts = {
        "voiture": 0,
        "moto": 0,
        "bus_hiace": 0,
        "camion": 0,
        "total": 0
    }

    annotated = image.copy()

    for result in results:
        for box in result.boxes:
            cls_id = int(box.cls[0])
            confidence = float(box.conf[0])
            class_name = model.names[cls_id]

            if class_name not in TARGET_CLASSES:
                continue

            label_fr = TARGET_CLASSES[class_name]
            counts[label_fr] += 1
            counts["total"] += 1

            x1, y1, x2, y2 = map(int, box.xyxy[0])

            cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 255, 0), 2)

            label = f"{label_fr} {confidence:.2f}"
            cv2.rectangle(annotated, (x1, y1 - 25), (x1 + 180, y1), (0, 0, 0), -1)
            cv2.putText(
                annotated,
                label,
                (x1 + 5, y1 - 7),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (255, 255, 255),
                2
            )

    summary = (
        f"Total: {counts['total']} | "
        f"Voitures: {counts['voiture']} | "
        f"Motos: {counts['moto']} | "
        f"Bus/Hiace: {counts['bus_hiace']} | "
        f"Camions: {counts['camion']}"
    )

    cv2.rectangle(annotated, (10, 10), (950, 55), (0, 0, 0), -1)
    cv2.putText(
        annotated,
        summary,
        (20, 45),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.75,
        (255, 255, 255),
        2
    )

    return annotated, counts


def process_image(model, source_path, output_dir, conf_threshold):
    image = cv2.imread(str(source_path))

    if image is None:
        raise FileNotFoundError(f"Impossible de lire l'image : {source_path}")

    annotated, counts = detect_vehicles(model, image, conf_threshold)

    output_image = output_dir / "detection_vehicules_resultat.jpg"
    output_json = output_dir / "detection_vehicules_resultat.json"

    cv2.imwrite(str(output_image), annotated)

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(counts, f, indent=4, ensure_ascii=False)

    print("\nDétection terminée sur image.")
    print(f"Image annotée : {output_image}")
    print(f"Fichier JSON  : {output_json}")
    print(f"Comptage      : {counts}")


def process_video(model, source_path, output_dir, conf_threshold):
    cap = cv2.VideoCapture(str(source_path))

    if not cap.isOpened():
        raise FileNotFoundError(f"Impossible de lire la vidéo : {source_path}")

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = cap.get(cv2.CAP_PROP_FPS)

    if fps <= 0:
        fps = 25

    output_video = output_dir / "detection_vehicules_video.mp4"
    output_capture = output_dir / "capture_detection_vehicules.jpg"
    output_json = output_dir / "detection_vehicules_video_resume.json"

    writer = cv2.VideoWriter(
        str(output_video),
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height)
    )

    global_counts = {
        "voiture": 0,
        "moto": 0,
        "bus_hiace": 0,
        "camion": 0,
        "total": 0
    }

    saved_capture = False

    while True:
        ret, frame = cap.read()

        if not ret:
            break

        annotated, counts = detect_vehicles(model, frame, conf_threshold)

        for key in global_counts:
            global_counts[key] += counts[key]

        writer.write(annotated)

        if not saved_capture and counts["total"] > 0:
            cv2.imwrite(str(output_capture), annotated)
            saved_capture = True

    cap.release()
    writer.release()

    with open(output_json, "w", encoding="utf-8") as f:
        json.dump(global_counts, f, indent=4, ensure_ascii=False)

    print("\nDétection terminée sur vidéo.")
    print(f"Vidéo annotée : {output_video}")
    print(f"Capture image : {output_capture}")
    print(f"Fichier JSON  : {output_json}")
    print(f"Comptage cumulé : {global_counts}")


def main():
    parser = argparse.ArgumentParser(
        description="Détection automatique des véhicules avec YOLO pour le corridor Lumumba/Kimbangu."
    )

    parser.add_argument("--source", required=True, help="Chemin vers l'image ou la vidéo.")
    parser.add_argument("--model", default="yolov8n.pt", help="Modèle YOLO : yolov8n.pt ou yolov8s.pt.")
    parser.add_argument("--conf", type=float, default=0.35, help="Seuil de confiance.")
    parser.add_argument("--output", default="results", help="Dossier de sortie.")

    args = parser.parse_args()

    source_path = Path(args.source)
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    if not source_path.exists():
        raise FileNotFoundError(f"Fichier source introuvable : {source_path}")

    print("Chargement du modèle YOLO...")
    model = YOLO(args.model)

    image_extensions = [".jpg", ".jpeg", ".png", ".bmp", ".webp"]
    video_extensions = [".mp4", ".avi", ".mov", ".mkv"]

    if source_path.suffix.lower() in image_extensions:
        process_image(model, source_path, output_dir, args.conf)

    elif source_path.suffix.lower() in video_extensions:
        process_video(model, source_path, output_dir, args.conf)

    else:
        raise ValueError("Format non supporté. Utilise une image ou une vidéo.")


if __name__ == "__main__":
    main()