<div align="center">

# Touchless Virtual Mouse

**Real-time, webcam-only desktop control powered by MediaPipe Hands, OpenCV, a 3-layer MLP classifier, and CustomTkinter.**

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![OpenCV](https://img.shields.io/badge/OpenCV-Computer%20Vision-5C3EE8?style=for-the-badge&logo=opencv&logoColor=white)](https://opencv.org/)
[![MediaPipe](https://img.shields.io/badge/MediaPipe-Hands%2021%20Landmarks-0097A7?style=for-the-badge&logo=google&logoColor=white)](https://developers.google.com/mediapipe)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-MLP%20Classifier-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![CustomTkinter](https://img.shields.io/badge/GUI-CustomTkinter-00D2FF?style=for-the-badge)](https://customtkinter.tomschimansky.com/)

[Features](#-features) • [Controls](#-modes--gesture-controls) • [Architecture](#-how-it-works) • [Dataset & Model](#-dataset--model) • [Quick Start](#-quick-start) • [Retraining](#-retraining-the-model)

</div>

---

## Overview

**Touchless Virtual Mouse** lets you move your cursor, click, present slides, and draw on a live screen overlay or whiteboard using nothing but a standard laptop webcam — no depth sensors, gloves, or GPU required.

It directly tackles the three biggest pain points of webcam gesture mice:

| Problem | How This Project Solves It |
| :--- | :--- |
| **Cursor jitter** | Deadzone (`4 px`) + adaptive **Exponential Moving Average (EMA)** smoothing + click-freeze during pinch |
| **Accidental triggers** | Starts `LOCKED` by default; requires a **2-second Peace Sign hold** (`1.2 s` cooldown) to toggle `LOCKED` ↔ `ACTIVE` |
| **Multi-hand interference** | **Primary User Depth Filter** tracks up to 2 hands and locks onto the closest one (largest bounding-box area) |

---

## Features

- **Primary User Depth Filter** — Automatically follows the hand closest to the camera and ignores background hands.
- **Adaptive EMA Smoothing** — Suppresses micro-tremors below `4.0 px` and boosts responsiveness (`alpha + 0.20`) on fast sweeps (`> 60 px`).
- **Safety Lock State Machine** — Launches in `LOCKED` mode; hold a verified `Peace Sign` for `2.0 s` to toggle control (or click the manual status button).
- **Hybrid Gesture Pipeline** — Combines a lightweight 3-layer MLP pose classifier (run every 3rd frame for speed) with geometric finger-state rules and pinch ratios.
- **3 Operating Modes** — Seamlessly switch between **Cursor Tracking**, **Presentation Mode**, and **Air-Canvas / Whiteboard**.
- **Multi-Threaded Architecture** — Camera capture, MediaPipe tracking, MLP inference, and OS control run on a background thread (`threading.Lock` protected) so the UI stays responsive.
- **Live Tuning Controls** — Adjust EMA smoothing (`0.10–0.88`), cursor speed (`0.5–1.8×`), and the depth filter toggle in real time.
- **DPI-Aware Windows Cursor** — Uses Win32 `SetCursorPos` on Windows for low-latency movement (falls back to `PyAutoGUI` on macOS/Linux).

---

## Modes & Gesture Controls

| Mode | Gesture | Action |
| :--- | :--- | :--- |
| **Any** | Hold `Peace Sign` (`2.0 s`) | Toggle `LOCKED` ↔ `ACTIVE` (`1.2 s` cooldown) |
| **Cursor** | Point (`Index` up) | Move cursor across the mapped active zone |
| **Cursor** | Thumb–Index pinch (`< 0.22×` hand size) | Left click (cursor freezes while pinching) |
| **Cursor** | `Index` + `Pinky` up | Double-click to open file (`0.6 s` cooldown) |
| **Presentation** | Open palm swipe left / right | Send `Left` / `Right` arrow key (`0.85 s` cooldown) |
| **Presentation** | Lower fingers | Falls back to normal cursor & pinch control |
| **Air-Canvas** | `1` finger up (`Index`) | Draw on transparent screen overlay or solid whiteboard (5 colors) |
| **Air-Canvas** | `3` fingers up (`Index` + `Middle` + `Ring`) | Spot-erase inside a `24 px` ring around fingertip |
| **Air-Canvas** | Hold `Fist` (`0.8 s`) | Clear the entire canvas |

> **Tip:** Press **`Esc`** at any time to minimize the Air-Canvas / Whiteboard overlay.

---

## How It Works

```mermaid
flowchart LR
    A["Webcam Frame\n(640×480 mirrored)"] --> B["vision_engine.py\nMediaPipe 21 Landmarks"]
    B --> C["Primary Hand Filter\nLargest Bounding Box"]
    C --> D["Wrist Normalization\n42 Features in [-1, 1]"]
    D --> E["gesture_model.pkl\n3-Layer MLP (every 3rd frame)"]
    B --> F["logic_core.py\nFinger Rules · EMA · State Machine · Swipe"]
    E --> F
    F --> G["camera_engine.py\nBackground Thread"]
    G --> H["Win32 / PyAutoGUI\nCursor · Clicks · Arrow Keys"]
    G --> I["ui_layout.py\nLive Feed · Overlay · Whiteboard"]
```

### Hybrid Runtime Design

- **MLP Classifier (`gesture_model.pkl`)**: Runs every 3rd frame (`frame_count % 3 == 0`) on the 42 normalized `(x, y)` coordinates to classify `Fist`, `Open_Palm`, or `Peace_Sign`. Its output drives the **`Peace_Sign` 2-second lock/unlock state machine** (double-checked with geometric finger states) and the live gesture readout in the UI.
- **Geometric Rules (`FingerHelper` & pinch ratios)**: Handle exact finger combinations for `Pointing`, `Open_File`, `Spot_Eraser`, thumb–index click detection, open-palm swipe tracking, drawing, and fist-to-clear — keeping responsiveness instant without needing extra training classes.

### Adaptive EMA Smoothing

In `logic_core.py`, cursor coordinates are smoothed using an **Exponential Moving Average (EMA)**:

$$\text{smoothed} = \alpha \cdot \text{current} + (1 - \alpha) \cdot \text{previous}$$

- Movements smaller than **`4.0 px`** are ignored (deadzone) to eliminate hand tremor.
- `base_alpha = max(0.08, 1.0 - smoothing)` controls stability.
- Fast hand sweeps (`> 60.0 px`) automatically boost `alpha` by `+0.20` (capped at `0.65`) so the cursor never feels sluggish.

---

## Dataset & Model

| Property | Value |
| :--- | :--- |
| **Dataset File** | `gesture_dataset.csv` |
| **Total Samples** | `180` balanced rows (`60 Fist`, `60 Open_Palm`, `60 Peace_Sign`) |
| **Features** | `v1`–`v42` — 21 `(x, y)` landmarks shifted relative to wrist `(0, 0)` and scaled by max absolute value to `[-1, 1]` |
| **Architecture** | `MLPClassifier(hidden_layer_sizes=(64, 32, 16), activation='relu', max_iter=1000, random_state=42)` |
| **Train / Test Split** | `80% / 20%` (`144` train / `36` test, `random_state=42`) |
| **Test Accuracy** | **100.0%** (`36 / 36` on the held-out split) |
| **Model File** | `gesture_model.pkl` (serialized via `pickle`) |

---

## Project Structure

```text
Virtual-Mouse/
├── main.py                                    # Entry point: CustomTkinter window + CameraEngine thread
├── ui_layout.py                               # Dark gradient UI, live feed, sliders, overlay & whiteboard
├── camera_engine.py                           # Multi-threaded capture, modes, HUD overlays, OS actions
├── vision_engine.py                           # MediaPipe Hands wrapper, depth filter, wrist normalization
├── logic_core.py                              # MathHelper, FingerHelper, EMASmoother, StateMachine, SwipeDetector
├── data_collector.py                          # Records 60-frame bursts per keypress into CSV
├── train_mlp.py                               # Trains the 3-layer MLP and saves gesture_model.pkl
├── gesture_dataset.csv                        # 180 normalized training samples (3 classes)
├── gesture_model.pkl                          # Trained scikit-learn MLP model
├── Gesture_Mouse_AI_Proposal.pdf              # Original project proposal
└── Touchless_Virtual_Mouse_Presentation_v3.pptx # Presentation slides
```

---

## Quick Start

### 1. Clone the repository

```bash
git clone https://github.com/Muhammad-Haseeb-Ali-Imran/Virtual-Mouse.git
cd Virtual-Mouse
```

### 2. Create a virtual environment and install dependencies

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install opencv-python mediapipe numpy pillow customtkinter pyautogui pandas scikit-learn
```

### 3. Run the application

```bash
python main.py
```

---

## Retraining the Model

To record new gesture samples (each keypress captures a **60-frame burst**):

```bash
python data_collector.py
```

| Key | Gesture Label |
| :---: | :--- |
| `F` | `Fist` |
| `P` | `Open_Palm` |
| `V` | `Peace_Sign` |
| `Q` | Quit collector |

Then retrain and overwrite `gesture_model.pkl`:

```bash
python train_mlp.py
```

---

## Future Improvements

- Expand the dataset across more users, hand orientations, and lighting conditions.
- Add sustained-pinch drag & drop and gesture-based system volume control.
- Formally benchmark cursor jitter, FPS, and end-to-end latency.
- Export the classifier to TensorFlow Lite for even lower CPU overhead.

---

## Author

<div align="center">

**Muhammad Haseeb Ali Imran**  
Reg. No. `558412` · `BSCS15-2K25AB` · SEECS, NUST  
*Artificial Intelligence — Semester 3 Project*

</div>
