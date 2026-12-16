
import supervision as sv
import numpy as np

tracker = sv.ByteTrack(frame_rate=5)


def suivre_personnes(detections):

    boxes = np.array([
        [d["x1"], d["y1"], d["x2"], d["y2"]]
        for d in detections
    ], dtype=np.float32).reshape(-1, 4)

    scores = np.array([
        d["conf"] for d in detections
    ], dtype=np.float32)

    postures = np.array([
        d.get("posture", "indetermine")
        for d in detections
    ], dtype=str)

    objets = sv.Detections(
        xyxy=boxes,
        confidence=scores,
        data={"posture": postures}
    )

    return tracker.update_with_detections(objets)
import supervision as sv
import numpy as np

tracker = sv.ByteTrack(frame_rate=5)


def suivre_personnes(detections):

    boxes = np.array([
        [d["x1"], d["y1"], d["x2"], d["y2"]]
        for d in detections
    ], dtype=np.float32).reshape(-1, 4)

    scores = np.array([
        d["conf"] for d in detections
    ], dtype=np.float32)

    objets = sv.Detections(
        xyxy=boxes,
        confidence=scores
    )

    return tracker.update_with_detections(objets)
