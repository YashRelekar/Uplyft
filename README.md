# Uplyft — Superpowered Reach for Spinal Muscular Atrophy

Uplyft is a lightweight, wheelchair-mounted robotic arm extension that restores upper-limb independence for people living with Spinal Muscular Atrophy (SMA) Types 2–4. SMA weakens the shoulder and elbow while leaving cognition and fine finger control intact — so Uplyft does the lifting, and the user stays in command.

This repository contains the **control software for Uplyft's end-effector**, the open-source [Pollen Robotics Amazing Hand](https://github.com/pollen-robotics/AmazingHand) — a low-cost (<200€), 3D-printable, 4-finger humanoid hand. This fork adds a complete assistive control layer on top of it: a one-click desktop control panel with a 16-gesture preset library, calibration tooling, safety stop, and simulation mode.

![Patterns](assets/Patterns_Overview.jpg)

## Why the Amazing Hand

![Hand Overview](assets/Hand_Overview.jpg)

- 8 DOF humanoid hand with 4 fingers, all actuators inside the hand, no cables
- ~400 g, low-cost (<200€), fully 3D-printable, open-source
- Each finger is driven by a parallel mechanism: 2× Feetech SCS0009 servos handle flexion/extension **and** abduction/adduction (splay)

![Finger Overview](assets/Finger_Overview.jpg)

That differential two-servo design is what makes expressive gestures possible: odd and even servo IDs mirror each other to curl a finger, and move synchronously to splay it — so the hand can pinch, point, grip a cup, and throw a peace sign from the same 8 actuators.

## The Uplyft system context

The hand is System 3 of the Uplyft architecture — mounted on a wheelchair rig via a circular wrist collar, fed by a timing-belt shoulder/elbow transmission that anchors all weight into an aluminum frame rather than the user's body. Full details are in the technical report:

- **System 1 — Shoulder actuator & structural frame** (T-slot aluminum rig)
- **System 2 — Elbow & forearm timing-belt transmission** (proximal motors, lightweight forearm)
- **System 3 — Amazing Hand end-effector** ← *this repository's control software*

| Subsystem | Specification |
|---|---|
| End-effector | Amazing Hand: 4 fingers, 8 DOF, ~400 g, 3D-printed skeleton + TPU shells |
| Actuators | 8× Feetech SCS0009 serial-bus servos (IDs 1–8) |
| Bus adapter | Waveshare Bus Servo Adapter, USB, 1,000,000 baud |
| Control host | Windows PC or Raspberry Pi (`/dev/ttyACM0`), driven via `rustypot` |
| Servo mapping | Index (1, 2) · Middle (3, 4) · Ring (5, 6) · Thumb (7, 8) |

## The control panel (`control_ui/`)

A desktop GUI built for accessibility: every gesture is one large click, the active gesture is highlighted, and safety controls are always visible.

![Control panel](control_ui/ui_gestures.png)

- **16 preset gestures** grouped into Base States, Functional Grips (ADL), and Expressive Gestures & Animations:

| Group | Gestures |
|---|---|
| Base States | Relaxed Hand · Gripped Hand (Fist) |
| Functional (ADL) | Tip Pinch · Lateral/Key Pinch · Tripod Grip · Power/Cylindrical Wrap · Index Point · Open Palm/Scoop |
| Expressive & Animations | Peace Sign · Thumbs Up · OK Sign · Shaka · Wave (3 cycles) · Beckon (3 cycles) · Finger Gun (double tap) · Finger Drum (loop) |

- **Safety first:** a prominent **RELAX (Torque Off)** button disables all servos instantly, **Stop Animation** cancels any running motion in ≤50 ms, and every servo target is clamped to ±95° of its calibrated middle position.
- **Non-blocking animations:** multi-step animations run on a background thread; clicking any gesture interrupts the current one immediately.
- **Calibration tab:** per-servo middle-position sliders (±45°) with live single-finger tests and one-click save to `presets.json` — tune the physical hand without touching code.
- **Simulation mode:** run the whole UI with no hardware attached, for demos, training, and testing.
- **All gestures are data:** every pose and animation keyframe lives in editable `presets.json` (per-servo deltas + timings), not in code.

## Setup

### Windows

```bat
cd control_ui
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

### Raspberry Pi (on-chair deployment)

```bash
sudo apt update && sudo apt install -y python3-venv
cd control_ui
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
sudo usermod -aG dialout $USER   # serial port access, then log out/in
python app.py
```

The serial port dropdown auto-detects the Waveshare adapter (`COMx` on Windows, `/dev/ttyACM0` on Linux). The UI works fine over Raspberry Pi Connect remote desktop, letting the Pi handle the serial bus directly on the chair.

## Repository layout

```text
control_ui/        Assistive control panel (this project's contribution)
PythonExample/     Upstream Python demos & calibration scripts
ArduinoExample/    Upstream Arduino demos (TTL interface)
cad/               STL/STEP files for the hand
docs/              Assembly guide, 3D printing tips, hand overview (PDFs)
assets/            Images used in this README
```

## Build resources (upstream)

The hand itself is documented in detail upstream. Build guides, BOM, and CAD are included in this fork:

- [BOM (Bill of Materials)](https://docs.google.com/spreadsheets/d/1QH2ePseqXjAhkWdS9oBYAcHPrxaxkSRCgM_kOK0m52E/edit?gid=1269903342#gid=1269903342)
- [3D Printing Guide](docs/AmazingHand_3DprintingTips.pdf) — ![3DPrint](assets/3DPrint.jpg)
- [Assembly Guide](docs/AmazingHand_Assembly.pdf) — ![Assembly](assets/Assembly.jpg)
- [Hand Overview](docs/AmazingHand_Overview.pdf)
- Onshape document (with named positions and servo angles): [Link](https://cad.onshape.com/documents/430ff184cf3dd9557aaff2be/w/e3658b7152c139971d22c688/e/bd399bf1860732c6c6a2ee45?renderMode=0&uiState=6867fd3ef773466d059edf0c)
- Ready-made kits: [Seeed Studio](https://www.seeedstudio.com/Amazing-Hand-Right-Hand-The-Open-Source-Robotic-Hand-Developer-Kit.html) · [WowRobo](https://shop.wowrobo.com/products/amazing-hand-the-open-source-robotic-hand-kit)

## Roadmap

- Migrate the control panel to the chair-mounted Raspberry Pi as a headless service behind the Uplyft companion app
- Per-preset speed/dwell tuning in the calibration drawer
- Ultra-low-force fingertip input triggers + computer-vision grasp planning
- Clinical user testing with SMA participants

## License & attribution

Uplyft is a student capstone project (HKUST ISDN 3001) built on the open-source Amazing Hand by Pollen Robotics.

- Software (this fork's `control_ui/`) is licensed under [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0)
- Mechanical design of the Amazing Hand is licensed under a [Creative Commons Attribution 4.0 International License][cc-by] — [![CC BY 4.0][cc-by-shield]][cc-by]

Huge thanks to the upstream authors and contributors — see the [upstream repository](https://github.com/pollen-robotics/AmazingHand) for the full credits, the community ecosystem, and the "Amazing Hand Enhanced" branch.

[cc-by]: http://creativecommons.org/licenses/by/4.0/
[cc-by-shield]: https://img.shields.io/badge/License-CC%20BY-lightgrey.svg
