# Intelligent Industrial Surveillance — NVIDIA Jetson Orin Nano

## Project Overview

Development of a distributed intelligent industrial surveillance system using three NVIDIA Jetson Orin Nano platforms.

The project focuses on operator tracking, behavioral analysis, motion prediction and industrial supervision.

## System Architecture

### Jetson 1 — Computer Vision and Acquisition

- Person detection using YOLO.
- Posture detection.
- Data transmission through MQTT.

### Jetson 2 — Intelligent Data Processing (My Contribution)

- MQTT data reception.
- Historical data storage in CSV format.
- Multi-object tracking.
- Behavioral and spatial analysis.
- Motion prediction.
- JSON and graphical result generation.
- Data transmission to Jetson 3 using SCP/SSH.

### Jetson 3 — Industrial Supervision

- Dashboard integration.
- Data visualization.
- Monitoring indicators and alerts.

## Implemented Features

| Feature | Algorithm / Method |
|---|---|
| Data reception | MQTT |
| Operator tracking | ByteTrack |
| Individual identification | Tracking IDs |
| Presence duration | Temporal analysis |
| Entry and exit counting | Virtual line crossing |
| Posture analysis | YOLO detection data |
| Posture duration | Temporal analysis |
| Prolonged immobility detection | Position analysis |
| Trajectory analysis | Spatial tracking |
| Speed estimation | Distance and time |
| Motion prediction | Kalman Filter |
| Operator clustering | DBSCAN |
| Occupancy heatmap | Gaussian smoothing |
| Result transmission | SCP / SSH |

## Technologies and Tools

- NVIDIA Jetson Orin Nano
- JetPack 6.2.1
- Ubuntu 22.04
- Python 3.10
- OpenCV
- NumPy
- Scikit-learn
- Supervision
- ByteTrack
- Matplotlib
- MQTT / Mosquitto
- JSON / CSV
- SSH / SCP
- Git / GitHub

## Experimental Results

The processing platform generates 10 JSON files and 4 graphical outputs for the industrial supervision dashboard.

- 39 reconstructed frames processed for tracking.
- 8 frames containing operator clusters detected with DBSCAN.
- 57 spatial detections analyzed for occupancy mapping.
- 54.39% of spatial detections located in the central area.

## Repository Structure

- `src/`: Python processing scripts.
- `data/`: Historical CSV datasets.
- `resultats/`: JSON analysis results.
- `graphiques/`: Graphical visualizations.

## Engineering Skills

Embedded artificial intelligence, computer vision, multi-object tracking, unsupervised machine learning, predictive algorithms, distributed systems, industrial communication, data processing and Linux development.

## Limitations

This project is an experimental industrial surveillance prototype.

Data analysis is performed offline. Spatial measurements are expressed in pixels and require camera calibration to obtain physical measurements.

The system is not a certified industrial safety system.
