# Amazing Hand Assistive Control UI

Desktop (Windows) control app for the open-source **Amazing Hand** — 8× Feetech SCS0009
servos on a Waveshare Bus Servo Adapter over USB, driven via `rustypot`/`numpy`.
Built for wheelchair-mounted assistive use (SMA): one-click poses, one-click
animations, big accessible buttons, and an always-visible emergency relax.

## Setup

```bat
cd control_ui
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Default serial port is **COM7 @ 1,000,000 baud** on Windows. The port dropdown
auto-populates from the system on startup (via pyserial); "Refresh ports"
re-enumerates.

## Running on a Raspberry Pi (Linux)

The app is pure Python — it runs unchanged on Raspberry Pi OS (Bookworm, 64-bit):

```bash
sudo apt update
sudo apt install -y python3-venv python3-pip
cd control_ui
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Notes for the Pi:

- The Waveshare Bus Servo Adapter appears as `/dev/ttyACM0` (or `ttyUSB0`) —
  select it in the dropdown. On Windows the same adapter is `COM7`.
- Add your user to the `dialout` group so the serial port is accessible
  without sudo: `sudo usermod -aG dialout $USER` (log out/in afterwards).
- If `pip install rustypot` has no prebuilt wheel for your setup, install Rust
  (`curl https://sh.rustup.rs -sSf | sh`) and retry, or run `pip install rustypot --no-binary rustypot`.
- The UI works fine over **Raspberry Pi Connect** / VNC remote desktop;
  use the Simulation switch until the adapter is plugged in.
- For a kiosk-style launch, create `~/start_hand.sh`:
  `cd /home/pi/control_ui && .venv/bin/python app.py`.


## Files

| File | Purpose |
|---|---|
| `hand_controller.py` | Thread-safe `HandController`: differential kinematics, angle clamping, torque control, cancellable background animations, dry-run mode |
| `presets.json` | All 16 gestures (poses + animations), middle-position calibration, group layout — edit freely, no code changes needed |
| `app.py` | `customtkinter` UI: gesture grid, active-pose highlight, speed slider, Stop/Relax, calibration tab |

## Safety & concurrency

- **Emergency Relax** sends torque-off (`write_torque_enable(id, 2)`) to all 8 servos;
  **Stop** cancels any running animation within ~50 ms.
- Animations run on a daemon thread with an `Event` cancellation token — the UI thread
  never sleeps.
- Every target is clamped to **[-95°, +95°]** relative to `MIDDLE_POS` before it is
  sent; deltas are cumulative per the spec: `middle + flex + abduction`.
- Serial failures surface as a status-bar message; the app falls back to
  **Simulation (dry-run)** so the UI stays testable without hardware.

## Calibration tab

Per-servo sliders set `MIDDLE_POS` (±45°); values apply live and are persisted
with **Save Calibration to JSON**. "Live finger test" buttons flex each finger
individually (index → middle → ring → thumb) to verify wiring and direction.

## Gesture dictionary recap

- Servos `1,2` = Index · `3,4` = Middle · `5,6` = Ring · `7,8` = Thumb.
- Flexion: odd IDs `+θ`, even IDs `−θ`. Abduction: both IDs same sign.
- 2 base states, 6 functional grips (ADL), 4 expressive poses, 4 animations
  (Wave ×3 cycles, Beckon ×3 cycles, Finger Gun double-tap, Finger Drum loop).
