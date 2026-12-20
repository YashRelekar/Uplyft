# HKUST ISDN 3001 Capstone Project Report — Fall 2026

# Uplyft: Superpowered Reach for Spinal Muscular Atrophy

**Team Members:** Yash, Chester, Joseph, Daisy  |  **Domain:** Wheelchair-Mounted Assistive Robotics

---

## 1. Project Idea & Clinical Motivation

Uplyft is a lightweight, wheelchair-mounted robotic arm extension engineered to restore upper-limb independence for individuals living with Spinal Muscular Atrophy (SMA) Types 2–4. SMA is a genetic neuromuscular disorder that causes progressive proximal muscle weakening and atrophy — primarily impairing the shoulder and elbow — while leaving cognitive ability and fine distal finger control largely intact.

Because SMA affects roughly 1 in 10,000 live births globally (with a 1 in 54 carrier rate and ~42% of diagnoses falling within Types 2–4), a large population of wheelchair users struggles to lift their arms against gravity to eat, drink, type, or reach objects, even though they retain subtle fingertip dexterity. Rather than strapping heavy motors onto weak limbs, Uplyft shifts all structural weight and lifting torque onto the wheelchair frame while letting the user's preserved finger movements remain in command.

**Problem Statement:** How might we design a lightweight wheelchair extension that empowers individuals with SMA Types 2–4 to independently complete activities of daily living using minimal input, without placing physical strain on their weak upper limbs or compromising wheelchair balance and affordability?

Within the Uplyft system, the **end-effector is the deciding element for independence**: reach only matters if the hand can then eat, drink, pinch, point, and gesture. This report therefore expands substantially on the design, software architecture, gesture library, safety engineering, and validation of the hand control subsystem, which was developed and iterated to a working desktop control panel.

---

## 2. User Study & Pivot from Wearable Exoskeleton to Wheelchair Mount

The team conducted a multi-stage user study combining preliminary interviews with four individuals across the SMA spectrum — Etienne (58, Type 2), Esten (40, Type 2), James (20, Type 3), and Earl (60, Type 4) — alongside follow-up prototype evaluations with Joyce (23, existing assistive arm user) and Koltin (19), plus a quantitative online survey (n = 14 respondents).

| Survey Metric (n = 13–14) | Key Quantitative Finding | Design Implication |
|---|---|---|
| Unaided Arm Hold Duration | 57.1% cannot hold their arm up for 0 seconds; 28.6% manage only 1–30 seconds. | Gravity compensation and external structural support are mandatory. |
| Comfortable Body-Worn Load | 35.7% tolerate 0 g directly on their arm/wrist; 21.4% tolerate under 100 g. | Body-worn exoskeletons add unacceptable load and risk shoulder dislocation. |
| Steering Capability When Supported | 50.0% can steer easily if 100% of arm weight is supported; 28.6% with mild effort. | Decouple lifting power from control via low-force fingertip triggers. |
| Weakest Upper-Limb Region | 38.5% report whole-arm weakness; 30.8% shoulder/upper arm; 23.1% elbow/forearm. | Motorized shoulder and elbow actuation must carry distal payload externally. |

**Design Pivot:** Early physical prototypes explored a wearable honeycomb-shell upper-arm and forearm exoskeleton (tested with an umbrella-holding task). User feedback revealed underarm pinching, restricted range of motion, incompatibility with joint contractures (where elbows may only extend to ~80° and wrists remain flexed), and dislocation risks. Consequently, the team pivoted from a body-worn exoskeleton to a wheelchair-mounted robotic extension that leaves the user's biological arm resting comfortably while performing reach and grasp tasks externally.

**Implication for the hand control interface (from this study):** every interaction with the hand had to be a **single large click** — no hold-and-drag, no fine sliders in the primary workflow, immediate visual confirmation of what the hand is doing, and an always-visible emergency stop. These constraints directly shaped the control panel described in Section 7.

---

## 3. Background Research & Market Landscape

According to secondary market data from Roots Analysis (2025), the global wheelchair-mounted robotic arm market is valued at USD 13.25 million in 2025 (up from USD 11.64 million in 2024) and is projected to reach USD 38.66 million by 2035 at an 11.3% CAGR, with Asia-Pacific exhibiting the fastest regional growth at 17.5% CAGR. Demand is driven by rising disability prevalence, aging demographics, healthcare reimbursement initiatives, and advances in low-power sensing and actuation.

Commercial and clinical benchmarks identified in the landscape include Kinova Robotics, Bionix, Ekso Bionics, Elite Robots, Hocoma, Ottobock, Permobil, and ReWalk. While existing commercial wheelchair manipulators demonstrate strong clinical utility, user interviews (notably Joyce, age 23) highlighted persistent pain points: high cost, bulky side-armrest mounting that obstructs table access, slow speed, and rigid control interfaces. Uplyft addresses these gaps through modular 3D-printed structures, proximal motor placement for low inertia, and accessible preset-driven control.

An additional survey finding informed the end-effector software: users rejected interfaces that require *continuous* fine control (e.g., per-joint teleoperation) but responded well to **named, meaningful actions** ("pinch", "point", "wave"). This is the core argument for the 16-preset gesture library rather than a raw joint-control interface, with a calibration drawer retained for researchers fitting the hand to a specific user.

---

## 4. Finalized System Specifications & Architecture

The finalized prototype integrates a modular T-slot aluminum wheelchair mounting frame with a three-subsystem robotic manipulator controlled via a PC-hosted serial interface and companion monitoring application.

| Parameter / Subsystem | Finalized Prototype Specification |
|---|---|
| Target User Group | Individuals with SMA Types 2–4 retaining distal finger micro-movement |
| Structural Mounting Frame | T-slot extruded aluminum profile rig with rigid side mounting plate and routing cutouts |
| Arm Kinematics & Drive | Base-mounted high-torque stepper actuation with timing-belt transmission to shoulder and elbow |
| End-Effector | Pollen Robotics Amazing Hand: 4 fingers, 8 DOF, ~400 g mass, rigid 3D-printed skeleton + TPU shells |
| Hand Actuators & Bus | 8× Feetech SCS0009 serial-bus servos (IDs 1–8) driven via Waveshare Bus Servo Adapter at 1,000,000 baud |
| Control & Software Stack | Python desktop controller (`rustypot` / `Scs0009PyController`) with 16 ADL/social presets + Uplyft companion UI; portable to Raspberry Pi for on-chair deployment |

### Three-System Architecture

1. **System 1 — Shoulder Actuator & Structural Frame:** Mounted on the wheelchair side support at shoulder height, this subsystem handles the highest gravitational torque load of the arm and anchors all mechanical forces directly into the aluminum wheelchair rig rather than the user's body.
2. **System 2 — Elbow & Forearm Timing-Belt Transmission:** Uses a timing-belt drive to position heavy drive motors near the proximal base rather than at the distal joints. Keeping the moving forearm lightweight preserves wheelchair center-of-gravity stability and enables smooth, low-inertia reach.
3. **System 3 — Amazing Hand End-Effector:** A self-contained 400 g, 8-DOF robotic hand mounted via a circular wrist collar. Each of the four fingers (Thumb, Index, Middle, Ring) uses two parallel SCS0009 servos driven differentially for both flexion/extension (curling) and abduction/adduction (side-to-side splay), paired with compliant TPU distal/proximal shells for safe grasping.

---

## 5. Component Design Details & Engineering Artifacts

The physical prototype combines CNC/laser-cut acrylic inspection panels, FDM 3D-printed structural housings, timing pulleys, and extruded aluminum profiles. Using transparent acrylic panels along the forearm and shoulder housing allowed rapid visual debugging of belt tension and wire routing during lab assembly.

*Figure 1: Fully assembled Uplyft prototype on the laboratory test rig, showing the T-slot aluminum frame, side-mounted shoulder stepper and belt drive, transparent forearm inspection housing, and distal 8-DOF Amazing Hand.*

### 5.1 End-Effector Software Component (developed this phase)

The complete hand control software lives in the `control_ui/` package of the project repository:

```text
control_ui/
├── app.py               # Desktop control panel UI (customtkinter)
├── hand_controller.py   # Thread-safe hand driver & kinematics engine
├── presets.json         # All 16 gestures + per-servo calibration (editable)
├── requirements.txt     # Python dependencies
└── README.md            # Setup & operating instructions (Windows + Raspberry Pi)
```

| Engineering Artifact | Description & Repository Reference |
|---|---|
| Mechanical CAD Assembly | Wheelchair extrusion rig, shoulder pulley housing, timing-belt forearm, and wrist flange — [Insert CAD Repository / Onshape Link] |
| Hand Control Source Code | Python `rustypot` driver, differential kinematics engine, 16-preset desktop GUI (`control_ui/` package) — [Insert GitHub / Permanent Code Repository URL] |
| Electrical & Wiring Schematics | Stepper driver wiring, external servo power distribution, and Waveshare UART/USB bus diagram — [Insert Circuit Diagram / Schematic Link] |
| Companion App UI Mockups | Uplyft mobile interface tracking daily weight assisted (kg), assist boost level, battery state, and sensor health — [Insert Figma / UI Design Link] |
| Gesture Preset Configuration | `presets.json` — externalized, human-editable definitions of all 16 gestures, animation keyframes, and middle-position calibration |

### 5.2 Electronics & Control Mapping

The eight SCS0009 servos inside the hand are daisy-chained to a Waveshare Bus Servo Adapter powered by an external regulated supply and connected to a host PC over USB (COM7 on Windows, `/dev/ttyACM0` on Linux) at 1 Mbps. Servo pairs map to fingers as Index (1, 2), Middle (3, 4), Ring (5, 6), and Thumb (7, 8), where odd and even IDs mirror directions during flexion/extension and move synchronously for abduction/adduction.

Torque modes follow the Feetech register convention used throughout the driver: `1` = torque on, `2` = torque off (emergency relax), `3` = free.

---

## 6. Hand Kinematics & Control Software Design

### 6.1 Differential Finger Kinematics

Each finger is driven by **two parallel servos** (one odd ID, one even ID) working differentially. Every servo target is computed from a single formula, superimposing two motion components:

θ_target = MIDDLE_POS[id] + Δ_flex[id] + Δ_abduct[id]  (degrees, converted to radians before `write_goal_position`)

- **Flexion / extension (curl vs. open):** odd and even servos move in **opposite** directions. Closing: odd IDs (+90° max), even IDs (−90° max). Opening: odd IDs (−60°), even IDs (+60°).
- **Abduction / adduction (splay):** odd and even servos move in the **same** direction by a smaller offset (±15° to ±25°), superimposed onto the flexion angle. This is what spreads the index and middle fingers apart for the peace sign or splays the ring/thumb for the shaka.
- **Safety clamp:** every target is clamped to **[−95°, +95°]** relative to `MIDDLE_POS` before transmission — computed across the *sum* of flexion and abduction, so a splayed curl can never exceed mechanical limits.

### 6.2 Software Architecture (`hand_controller.py`)

The `HandController` class wraps `rustypot.Scs0009PyController` and is the single hardware access point for the UI. Design decisions:

- **Thread safety:** a re-entrant lock serializes all serial writes; the UI thread never touches the bus directly.
- **Non-blocking animations:** every multi-step animation runs on a daemon thread with an `Event` cancellation token. Cancellation is checked in ≤50 ms slices (the hold timer sleeps in small increments), so clicking **Stop** or any other gesture interrupts the current motion almost instantly.
- **Target memory:** the controller remembers each servo's last commanded target, enabling *partial* updates — micro-curl animation steps command only the moving finger while the others hold their position, instead of snapping to center.
- **Dry-run / simulation mode:** if no COM port is present (or the user enables Simulation), all motion logic executes against a null transport. This allowed the entire UI and gesture library to be developed, tested, and demonstrated without hardware attached.
- **Graceful serial failure:** disconnects surface as human-readable status-bar messages rather than crashes, and the system automatically falls back to simulation.

### 6.3 The 16-Gesture Preset Library (`presets.json`)

All gestures are stored as data (per-servo deltas + keyframe timings), not code, so angles can be tuned on the physical hand without touching the UI. Per-servo values are given relative to `MIDDLE_POS`; sign convention: curl is positive on odd IDs / negative on even IDs.

**A. Base States (2)**

| Gesture | Definition |
|---|---|
| Relaxed Hand | Loose natural resting posture, all fingers slightly extended (−20°/+20°) |
| Gripped Hand (Fist) | All four fingers fully curled (+90°/−90°) |

**B. Functional Grips — Activities of Daily Living (6)**

| Gesture | Design intent & key angles |
|---|---|
| Tip Pinch | Thumb (85°) + Index (80°) flexed to meet at the fingertips; Middle/Ring relaxed partly out of the way; slight thumb splay toward index |
| Lateral / Key Pinch | Index (55°), Middle & Ring (85°) form a supportive base; Thumb flexed (30°) with lateral (−12°) splay against the index side |
| Tripod Grip | Thumb, Index, Middle at 55° form a three-jaw cradle; Ring fully curled (90°) |
| Power / Cylindrical Wrap | All fingers at ~70° of curl (65–75% of full grip) to conform around cups and bottles |
| Index Point | Index fully extended (−60°/+60°); Thumb, Middle, Ring curled (90°) |
| Open Palm / Scoop | All fingers fully extended (−60°/+60°), tightly adducted (zero splay) |

**C. Expressive Gestures & Animations (8)**

| Gesture | Type | Definition |
|---|---|---|
| Peace / Victory | Pose | Index + Middle extended (−60°/+60°) and splayed apart (±20°) into a V; Thumb + Ring curled |
| Thumbs Up | Pose | Thumb extended (−60°/+60°); other three fingers curled into a fist |
| OK Sign | Pose | Thumb (95°) and Index (92°) curled so the fingertips close into a circle; Middle + Ring extended with slight splay |
| Shaka / Hang Loose | Pose | Thumb + Ring extended with outward splay (±15°); Index + Middle curled |
| Wave / Hello | Animation (3 cycles) | Open palm, then full-hand abduction sweeps −25° ↔ +25° across three cycles, returning to Relaxed |
| Beckon / "Come Here" | Animation (3 cycles) | Thumb/Middle/Ring curled; Index cycles between extended (−60°) and hooked (+55°) three times |
| Finger Drum / Breathing | Animation (loop) | Subtle +15°/−15° micro-curl ripple rolling Index → Middle → Ring → Middle until stopped |
| Finger Gun / Double Tap | Animation | Index extended, Thumb up; quick double flexion "click" of the thumb |

### 6.4 Safety & Concurrency Model

- The UI thread is **never blocked**: all `time.sleep()`-style waiting happens on the animation worker thread only.
- **Emergency Relax** (always visible, red, top bar) sends torque-off to all eight servos and clears the motion target memory, so the hand is physically limp within one serial write cycle.
- **Stop Animation** cancels any running animation in ≤50 ms and clears the active-pose highlight.
- Angle clamping (±95° relative to middle) is enforced inside the controller, not trusted to the preset file — even a hand-edited `presets.json` cannot command an out-of-range position.
- Torque is disabled on disconnect and app close.

---

## 7. Control Panel UI — Design, Iteration & Accessibility

The desktop control panel (`app.py`, Python + customtkinter) is the operator's single surface for driving the hand. It was designed against the accessibility requirements from the user study (single-click operation, large targets, zero ambiguity).

### 7.1 Layout

```text
┌──────────────────────────────────────────────────────────────┐
│ COM7 ▾  Refresh ports  Connect      Speed ────○──  Simulation │
│ Stop Animation   RELAX — Torque Off   Ready · simulation mode │
├──────────────────────────────────────────────────────────────┤
│ [ Gestures | Calibration ]                                    │
│                                                                │
│ Base States                                                    │
│ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐            │
│ │ Relaxed Hand │ │ Fist         │ │   ...        │            │
│ └──────────────┘ └──────────────┘ └──────────────┘            │
│ Functional Grips (ADL)    ← 3-column grid of 76 pt buttons →   │
│ Expressive Gestures & Animations   (scrollable, grouped)       │
└──────────────────────────────────────────────────────────────┘
```

Key behaviors:

- **Grouped 3-column button grid**, grouped into Base States / Functional Grips / Expressive Gestures, with a large scrollable area and mouse-wheel scrolling.
- **Active-state highlighting:** the currently active pose or animation turns accent orange, giving instant confirmation of what the hand is doing; the highlight clears automatically when an animation ends or is stopped.
- **One-click interrupt:** clicking any other button cancels the current animation before starting the new motion.
- **Speed slider (1–8)** maps to the Feetech goal-speed register, so users can slow gestures down for safety evaluation.
- **Calibration tab:** per-servo middle-position sliders (±45°), a live single-finger curl test per finger (to verify wiring and direction after assembly), and **Save Calibration to JSON** — hardware offsets are tunable in the field without editing code.
- **Simulation switch:** drives the entire UI with the hand unplugged, for training, demos, and UI testing.

### 7.2 Iterative hardware tuning

The gesture library was tuned on the physical hand over three review rounds:

1. **Peace sign** initially converged the index and middle fingers; the splay sign convention was inverted (index +20°, middle −20°) so the two fingers spread into a proper V.
2. **OK sign** was adjusted for fingertip contact — index deepened to 92° and thumb to the 95° clamp limit so the tips press closed into a circle.
3. **Finger gun** was corrected to keep the middle finger extended alongside the index during both thumb taps, matching the intended gesture.

Each round consisted of: edit `presets.json` → restart the panel → test on hardware → re-measure. Because presets are data, no code changed in any round.

---

## 8. Results & Tests on the Prototype

### 8.1 Off-hardware (logic) verification

An automated test pass validated the controller without hardware:

- All 16 preset definitions load and merge into valid per-servo targets (every flexion + abduction combination within the ±95° clamp).
- **Differential math checked numerically:** e.g., a +90° curl with +10° splay on the index produces servo-1 target +95° (clamped) and servo-2 target −80° (additive splay on the mirrored servo), exactly per the kinematics formula.
- **Partial-target holding:** commanding only servo 1, then only servo 3, leaves all other servos holding their previous targets (verified numerically) — the mechanism that makes the finger-drum ripple work.
- **Animation threading:** a looping animation starts on a worker thread, reports `animating` within 300 ms, and is fully stopped within 150 ms of a stop request.
- **Calibration round-trip:** offsets saved to `presets.json` reload exactly.

### 8.2 UI verification

- The real UI was launched and every one of the 16 gesture handlers was exercised end-to-end in simulation (pose dispatch, animation playback, cancellation, relax, calibration save) with zero errors.
- Thread-safety fix verified: controller status callbacks are marshalled to the UI thread via a queue (no Tkinter calls from worker threads — confirmed by a full 16-gesture sweep with no exceptions).
- Screenshot review of the final layout confirmed the 3-column grid, active-state accent, and always-visible safety controls.

### 8.3 Benchtop & functional validation (with hardware)

Benchtop integration verified full mechanical assembly of the aluminum wheelchair frame, timing-belt shoulder/elbow transmission, and 8-DOF hand actuation. The Python control pipeline successfully commanded synchronized multi-servo trajectories over the 1 Mbps serial bus across all six functional ADL grips (Precision Tip Pinch, Lateral Key Pinch, Tripod Grip, Cylindrical Wrap, Index Point, Open-Palm Scoop) and all expressive gestures (Peace Sign, Thumbs Up, Wave, Beckoning, OK Sign, Finger Gun, Shaka), with the three hardware-tuning iterations described in Section 7.2.

### 8.4 Deployment target: Raspberry Pi (in progress)

The control panel was made host-agnostic for on-chair deployment:

- Port enumeration is platform-independent (COMx on Windows, `/dev/ttyACM*`/`ttyUSB*` on Linux), auto-populating at startup.
- Documented Pi path: Raspberry Pi OS (64-bit) + `python3-venv` + the same `requirements.txt`; serial access via the `dialout` group; remote operation via **Raspberry Pi Connect**, where the operator drives the same desktop UI over the remote desktop session while the Pi handles the serial bus directly.
- The Waveshare adapter presents identically on both platforms, so `presets.json` calibration transfers between the tuning PC and the chair-mounted Pi unchanged.

---

## 9. Future Refinements (Feb–Jun 2027)

Prototype evaluation identified key areas for clinical translation:

- **Compact & Retractable Form Factor:** Redesigning the mounting frame so the arm stows flush behind or beside the wheelchair to clear narrow doorways and fit under dining/desk tables.
- **Direct Joint Motors & Weight Reduction:** Replacing external belt/frame assemblies with integrated joint actuators and encoders, alongside FEA lightweighting, to preserve wheelchair balance on slopes and extend battery life.
- **Refined Low-Force Joystick & AI Vision:** Integrating ultra-low-force fingertip input triggers and computer-vision grasp planning to minimize cognitive load during daily use, followed by clinical user testing with SMA participants.
- **Hand-control extensions:** migrate the control panel to the chair-mounted Raspberry Pi as a headless service with the companion mobile UI (the 16-preset API already abstracts motion from UI); add per-preset speed/dwell tuning in the calibration drawer; and log gesture usage to inform which presets earn prime placement in the low-force joystick mapping.

---

## References

1. Roots Analysis. (2025). *Wheelchair Mounted Robotic Arms Market: Distribution by Geographical Regions, Till 2035 (USD Million).* Cited in Uplyft ISDN 3001 Fall 2026 Project Presentation.
2. Pollen Robotics. *AmazingHand — open-source 4-finger, 8-DOF robotic hand.* https://github.com/pollen-robotics/AmazingHand
3. Feetech. *SCS0009 Serial Bus Servo — Communication Protocol Manual.*
4. Waveshare. *Bus Servo Adapter (B) — User Manual.*
5. `rustypot` — Rust/Python serial bus servo control library. https://github.com/pollen-robotics/rustypot
