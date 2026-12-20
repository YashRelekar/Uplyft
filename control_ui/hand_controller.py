"""
Thread-safe controller for the Amazing Hand (8x Feetech SCS0009 via Waveshare USB adapter).

Implements the differential finger kinematics documented in the handoff spec:

    theta_target = MIDDLE_POS[id] + FLEX[id] + ABDUCT[id]      (degrees)

- Flexion / extension: odd IDs move one way, even IDs the mirrored opposite way.
- Abduction / adduction: odd and even IDs move the SAME direction (small angle).

All targets are clamped to [-95, +95] degrees relative to MIDDLE_POS before
being converted to radians and sent to `rustypot.Scs0009PyController`.
Multi-step animations run on a background thread with an Event-based
cancellation token so the UI thread is never blocked.
"""

from __future__ import annotations

import json
import threading
import time
import logging

import numpy as np

try:
    from rustypot import Scs0009PyController
except ImportError:  # allows UI import / dry-run on machines without rustypot
    Scs0009PyController = None

SERVO_IDS = [1, 2, 3, 4, 5, 6, 7, 8]
FINGERS = ["Index", "Middle", "Ring", "Thumb"]          # servo pairs by finger
FINGER_IDS = {f: (2 * i + 1, 2 * i + 2) for i, f in enumerate(FINGERS)}

ANGLE_LIMIT = 95.0           # mechanical safety clamp (deg, relative to middle)
DEFAULT_PORT = "COM7"
BAUDRATE = 1_000_000
DEFAULT_SPEED = 6


def is_odd(id_: int) -> bool:
    return id_ % 2 == 1


def clamp(deg: float) -> float:
    return max(-ANGLE_LIMIT, min(ANGLE_LIMIT, deg))


def flex_deltas(fingers: dict[str, float]) -> dict[int, float]:
    """Per-finger flexion dict -> per-servo deltas. +curl, -extend."""
    out: dict[int, float] = {}
    for finger, amount in fingers.items():
        odd, even = FINGER_IDS[finger]
        out[odd] = clamp(+amount)
        out[even] = clamp(-amount)
    return out


def abduct_deltas(fingers: dict[str, float]) -> dict[int, float]:
    """Per-finger splay dict -> per-servo deltas (+/- same sign on both servos)."""
    out: dict[int, float] = {}
    for finger, amount in fingers.items():
        odd, even = FINGER_IDS[finger]
        out[odd] = clamp(+amount)
        out[even] = clamp(+amount)
    return out


def merged_deltas(step: dict) -> dict[int, float]:
    """Combine a step's 'deltas' with its optional 'splay' (finger index 1..4 = Index..Thumb).

    Abduction is additive: same sign on both servos of the finger, superimposed
    onto the flexion delta per the spec formula.
    """
    deltas = {int(k): float(v) for k, v in step.get("deltas", {}).items()}
    for f_key, amount in step.get("splay", {}).items():
        odd, even = FINGER_IDS[FINGERS[int(f_key) - 1]]
        deltas[odd] = deltas.get(odd, 0.0) + float(amount)
        deltas[even] = deltas.get(even, 0.0) + float(amount)
    return deltas


class HandController:
    """Thread-safe wrapper around Scs0009PyController with dry-run support."""

    def __init__(self, presets_path: str):
        self._lock = threading.RLock()
        self._client = None
        self._connected = False
        self._dry_run = True
        self._torque_on = False
        self._middle_pos: dict[int, float] = {i: 0.0 for i in SERVO_IDS}
        self._stop_event = threading.Event()
        self._anim_thread: threading.Thread | None = None
        self._last_targets: dict[int, float] | None = None
        self._status_cb = lambda msg: None
        self.presets_path = presets_path
        self.presets = self.load_presets(presets_path)
        self.set_middle_pos(self.presets.get("middle_pos", {}))

    # ------------------------------------------------------------------ setup

    def load_presets(self, path: str) -> dict:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    def save_presets(self) -> None:
        self.presets["middle_pos"] = {str(i): self._middle_pos[i] for i in SERVO_IDS}
        with open(self.presets_path, "w", encoding="utf-8") as f:
            json.dump(self.presets, f, indent=2)

    def set_middle_pos(self, values: dict) -> None:
        with self._lock:
            for i in SERVO_IDS:
                self._middle_pos[i] = float(values.get(str(i), values.get(i, 0.0)))

    def get_middle_pos(self) -> dict[int, float]:
        with self._lock:
            return dict(self._middle_pos)

    def set_status_callback(self, cb) -> None:
        self._status_cb = cb

    def _status(self, msg: str) -> None:
        self._status_cb(msg)

    # ------------------------------------------------------------ connection

    def connect(self, port: str, baudrate: int = BAUDRATE, timeout: float = 0.5) -> bool:
        with self._lock:
            self.disconnect()
            if Scs0009PyController is None:
                self._status("rustypot not installed - staying in simulation mode")
                return False
            try:
                self._client = Scs0009PyController(
                    serial_port=port, baudrate=baudrate, timeout=timeout
                )
                self._connected = True
                self._dry_run = False
                self._status(f"Connected on {port}")
                return True
            except Exception as exc:  # serial failure -> graceful fallback
                self._client = None
                self._connected = False
                self._dry_run = True
                self._status(f"Could not open {port}: {exc} - simulation mode")
                return False

    def disconnect(self) -> None:
        self.stop_animation()
        with self._lock:
            if self._connected:
                try:
                    self._disable_torque()
                except Exception:
                    pass
            self._client = None
            self._connected = False
            self._dry_run = True

    @property
    def is_connected(self) -> bool:
        return self._connected and not self._dry_run

    def enable_simulation(self, enabled: bool) -> None:
        with self._lock:
            self._dry_run = enabled
            if enabled:
                self._status("Simulation (dry-run) mode ON")
            else:
                self._status("Simulation mode OFF")

    # ----------------------------------------------------------------- torque

    @property
    def torque_enabled(self) -> bool:
        return self._connected and self._torque_on

    def enable_torque(self) -> None:
        self._write_torque(1)
        self._torque_on = True
        self._status("Torque ON")

    def disable_torque(self) -> None:
        """Emergency relax: torque off on every servo (value 2)."""
        self._write_torque(2)
        self._torque_on = False
        self.reset_targets()
        self._status("EMERGENCY RELAX - torque OFF")

    def _write_torque(self, value: int) -> None:
        with self._lock:
            if not self.is_connected:
                self._status("Torque command ignored (simulation mode)")
                return
            try:
                for sid in SERVO_IDS:
                    self._client.write_torque_enable(sid, value)
            except Exception as exc:
                self._status(f"Serial error during torque command: {exc}")

    # ------------------------------------------------------------ raw motion

    def _send_targets(self, targets: dict[int, float], speed: int) -> None:
        """targets: absolute degrees (already includes middle offset), clamped."""
        with self._lock:
            if not self.is_connected:
                return
            try:
                for sid in SERVO_IDS:
                    self._client.write_goal_speed(sid, speed)
                    self._client.write_goal_position(
                        sid, np.deg2rad(targets[sid])
                    )
                time.sleep(0.01)
            except Exception as exc:
                self._status(f"Serial error during motion: {exc}")

    def set_deltas(self, deltas: dict[int, float], speed: int = DEFAULT_SPEED) -> dict[int, float]:
        """Send one pose from per-servo deltas (flexion +/-, abduction same-sign).

        Servos missing from `deltas` hold their previous target (targets are
        absolute: middle + clamped delta)."""
        deltas = {int(k): float(v) for k, v in deltas.items()}
        middle = self.get_middle_pos()
        targets = dict(self._last_targets or {})
        with self._lock:
            for sid in SERVO_IDS:
                if sid in deltas:
                    targets[sid] = middle[sid] + clamp(deltas[sid])
                targets.setdefault(sid, middle[sid])
            self._last_targets = dict(targets)
        self._send_targets(targets, speed)
        return targets

    def reset_targets(self) -> None:
        """Forget held targets (e.g. after torque off) so the next pose rebuilds from middle."""
        self._last_targets = None

    # ------------------------------------------------------------- animation

    def play(self, steps: list[dict], speed: int, loop: bool = False) -> None:
        """Play keyframes: [{'deltas': {id: deg}, 'hold': sec}, ...].

        Runs on a background thread; safe to interrupt via stop_animation().
        """
        self.stop_animation()
        self._stop_event.clear()
        self._anim_thread = threading.Thread(
            target=self._run_steps, args=(steps, speed, loop), daemon=True
        )
        self._anim_thread.start()

    def stop_animation(self) -> None:
        self._stop_event.set()
        t = self._anim_thread
        if t and t.is_alive() and t is not threading.current_thread():
            t.join(timeout=2.0)

    @property
    def animating(self) -> bool:
        return self._anim_thread is not None and self._anim_thread.is_alive() \
            and not self._stop_event.is_set()

    def _run_steps(self, steps: list[dict], speed: int, loop: bool) -> None:
        try:
            active = loop
            while True:
                for step in steps:
                    if self._stop_event.is_set():
                        return
                    self.set_deltas(merged_deltas(step), speed)
                    if self._wait(step.get("hold", 0.4)):
                        return
                if not loop:
                    return
        finally:
            self._anim_ended()

    def _wait(self, seconds: float) -> bool:
        """Sleep in small slices so a stop request lands within ~50 ms. True if cancelled."""
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if self._stop_event.is_set():
                return True
            time.sleep(min(0.05, max(0.0, end - time.monotonic())))
        return self._stop_event.is_set()

    def _anim_ended(self) -> None:
        self._status_cb("__anim_done__")


log = logging.getLogger(__name__)
