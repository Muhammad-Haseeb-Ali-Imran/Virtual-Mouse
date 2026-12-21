# Touchless Gesture-Based Virtual Mouse

A real-time, webcam-only desktop control application built with **MediaPipe Hands**, **OpenCV**, a lightweight **3-layer MLP classifier**, and a **CustomTkinter** GUI.

It runs completely on a standard laptop CPU with no extra hardware, and directly addresses three common problems with webcam gesture mice: **cursor jitter**, **accidental triggers**, and **multi-hand interference**.

---

## Features

- **Primary User Depth Filter** — Tracks up to two hands and follows only the closest one (largest bounding-box area).
- **Adaptive EMA Smoothing** — Filters out micro-jitter below `4 px` while boosting responsiveness on fast sweeps (`> 60 px`).
- **2-Second Peace Sign Lock-In** — Starts in `LOCKED` mode on launch; hold a Peace Sign for `2 s` (with a `1.2 s` cooldown) to toggle `LOCKED` ↔ `ACTIVE`.
- **Hybrid Gesture Recognition** — Combines a trained MLP pose classifier (run every 3rd frame) with geometric finger-state checks.
- **Multi-Threaded Architecture** — Camera capture, inference, and OS actions run on a background thread so the UI stays responsive.
- **Live Controls** — Adjust EMA smoothing (`0.10–0.88`), cursor speed (`0.5–1.8×`), and the depth filter switch directly from the desktop app.

---

## Modes & Gesture Controls

| Mode | Gesture | Action |
| :--- | :--- | :--- |
| **Any** | Hold `Peace Sign` (2 s) | Toggle `LOCKED` / `ACTIVE` |
| **Cursor** | Point (`Index` up) | Move cursor (DPI-aware `SetCursorPos` on Windows) |
| **Cursor** | Thumb–index pinch | Left click (cursor briefly freezes for accuracy) |
| **Cursor** | `Index` + `Pinky` up | Double-click to open file (`0.6 s` cooldown) |
| **Presentation** | Open palm swipe left / right | Send `Left` / `Right` arrow key (`0.85 s` cooldown) |
| **Presentation** | Lower fingers | Falls back to normal cursor & pinch control |
| **Air-Canvas** | `1` finger up | Draw on transparent screen overlay or solid whiteboard (5 colors) |
| **Air-Canvas** | `3` fingers up | Spot-erase inside a `24 px` ring around fingertip |
| **Air-Canvas** | Hold `Fist` (0.8 s) | Clear the entire canvas |

Press **`Esc`** to minimize the whiteboard overlay.

---

## How It Works

```text
UI Layer (main.py · ui_layout.py)
        │
        ▼
Background Camera Thread (camera_engine.py)
        │
        ├── vision_engine.py   →  640×480 mirrored frame, MediaPipe 21 landmarks,
        │                         largest-bbox primary hand filter, wrist normalization (42 features)
        ├── gesture_model.pkl  →  3-layer MLPClassifier (every 3rd frame)
        ├── logic_core.py      →  FingerHelper, EMASmoother, StateMachine, SwipeDetector
        └── Win32 / PyAutoGUI  →  Cursor movement, clicks, arrow keys, canvas draw queue
```

---

## Project Structure

```text
.
├── main.py                                    # App entry point (CustomTkinter window + camera thread)
├── ui_layout.py                               # Dark gradient UI, live video feed, sliders, overlay & whiteboard
├── camera_engine.py                           # Multi-threaded capture, modes, HUD overlays, OS control
├── vision_engine.py                           # MediaPipe Hands wrapper, depth filter, landmark normalization
├── logic_core.py                              # MathHelper, FingerHelper, EMASmoother, StateMachine, SwipeDetector
├── data_collector.py                          # Records 60-frame bursts per keypress into CSV
├── train_mlp.py                               # Trains the 3-layer MLP and saves gesture_model.pkl
├── gesture_dataset.csv                        # 180 normalized samples (60 Fist, 60 Open_Palm, 60 Peace_Sign)
├── gesture_model.pkl                          # Trained scikit-learn MLP model
├── Gesture_Mouse_AI_Proposal.pdf              # Original project proposal
└── Touchless_Virtual_Mouse_Presentation_v3.pptx # Presentation slides
```

---

## Dataset & Model

- **Dataset (`gesture_dataset.csv`):** 180 balanced rows (`60 Fist`, `60 Open_Palm`, `60 Peace_Sign`).
- **Features (`v1`–`v42`):** The `(x, y)` coordinates of 21 hand landmarks shifted relative to the wrist `(0, 0)` and scaled by the maximum absolute value so they lie in `[-1, 1]`.
- **Model (`train_mlp.py`):** `MLPClassifier(hidden_layer_sizes=(64, 32, 16), activation='relu', max_iter=1000, random_state=42)` trained on an 80/20 split (`144` train / `36` test).
- **Test Accuracy:** **100.0%** (`36 / 36` on the held-out split).
- **Hybrid Validation:** Geometric finger rules double-check `Peace_Sign` and handle `Pointing`, `Open_File`, `Spot_Eraser`, and pinch clicks without needing extra training classes.

---

## Getting Started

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

## Retraining the Model (Optional)

To collect new gesture samples (press `F` for Fist, `P` for Open Palm, `V` for Peace Sign, `Q` to quit; each press captures 60 frames):

```bash
python data_collector.py
```

Then retrain and overwrite `gesture_model.pkl`:

```bash
python train_mlp.py
```

---

## Future Improvements

- Expand the dataset across more users, hand angles, and lighting conditions.
- Add sustained-pinch drag & drop and gesture-based volume control.
- Benchmark cursor jitter, FPS, and end-to-end latency formally.
- Export the classifier to TensorFlow Lite for even lower CPU overhead.

---

## Author

**Muhammad Haseeb Ali Imran**  
Reg. No. 558412 · BSCS15-2K25AB · SEECS, NUST  
*Artificial Intelligence — Semester 3 Project*
