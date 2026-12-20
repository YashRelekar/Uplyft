"""
Amazing Hand Assistive Control UI (desktop prototype).

Run:  python app.py
Windows / Python 3.10+. Requires: customtkinter, rustypot, numpy.
Hardware absent? Toggle "Simulation" (or leave Connect unpressed) and the UI
still drives animations with a dry-run controller.
"""

from __future__ import annotations

import threading
import tkinter as tk
from tkinter import messagebox, ttk

import customtkinter as ctk

from hand_controller import (
    DEFAULT_SPEED,
    FINGERS,
    SERVO_IDS,
    HandController,
    merged_deltas,
)

import os
import queue
import sys

CTK_DIR = os.path.dirname(os.path.abspath(__file__))
PRESETS_PATH = os.path.join(CTK_DIR, "presets.json")

BG_DARK = "#1D1E23"
PANEL = "#2A2C33"
ACCENT = "#E8590C"          # single expressive accent for active states / danger-lite
STOP_RED = "#D9480F"
COLUMNS = 3                 # gesture buttons per row
GESTURE_H = 76              # generous, accessible tap height
TEXT = {"fg_color": "transparent"}

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Amazing Hand Control")
        self.geometry("980x740+60+30")
        self.minsize(820, 640)
        self.configure(fg_color=BG_DARK)

        self.hand = HandController(PRESETS_PATH)
        self._status_queue: queue.Queue[str] = queue.Queue()
        self.hand.set_status_callback(self._on_controller_status)
        self._after_id: str | None = None

        self._build_top_bar()
        self._refresh_ports()
        self._build_body()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._drain_status_queue()
        self._set_status("Ready - simulation mode (not connected)")

    # ---------------------------------------------------------------- top bar

    def _build_top_bar(self) -> None:
        bar = ctk.CTkFrame(self, fg_color=PANEL, corner_radius=0)
        bar.pack(side="top", fill="x")

        # Row 1: connection
        conn = ctk.CTkFrame(bar, fg_color="transparent")
        conn.pack(fill="x", padx=12, pady=(10, 2))
        self.port_var = tk.StringVar(value="COM7")
        self.port_menu = ctk.CTkOptionMenu(conn, values=["COM7"], variable=self.port_var, width=140, height=36)
        self.port_menu.pack(side="left")
        ctk.CTkButton(conn, text="Refresh ports", width=120, height=36,
                      fg_color="#3A3B42", hover_color="#45464D", command=self._refresh_ports).pack(side="left", padx=8)
        self.connect_btn = ctk.CTkButton(conn, text="Connect", width=140, height=36,
                                         fg_color="#3A3B42", hover_color="#45464D", command=self._toggle_connect)
        self.connect_btn.pack(side="left")
        ctk.CTkLabel(conn, text="Speed").pack(side="left", padx=(20, 6))
        self.speed = tk.IntVar(value=DEFAULT_SPEED)
        ctk.CTkSlider(conn, from_=1, to=8, number_of_steps=7, variable=self.speed, width=160).pack(side="left")
        self.sim_var = tk.BooleanVar(value=True)
        ctk.CTkSwitch(conn, text="Simulation", variable=self.sim_var, command=self._toggle_sim).pack(side="left", padx=20)

        # Row 2: safety, always in the same place, big
        safety = ctk.CTkFrame(bar, fg_color="transparent")
        safety.pack(fill="x", padx=12, pady=(2, 10))
        self.stop_btn = ctk.CTkButton(
            safety, text="Stop Animation", width=160, height=44,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color="#4A4B52", hover_color="#5E5F66",
            command=self._stop_animation,
        )
        self.stop_btn.pack(side="left")
        self.relax_btn = ctk.CTkButton(
            safety, text="RELAX — Torque Off", width=220, height=44,
            font=ctk.CTkFont(size=15, weight="bold"),
            fg_color=STOP_RED, hover_color="#F76707",
            command=self._relax,
        )
        self.relax_btn.pack(side="left", padx=8)
        self.status_bar = ctk.CTkLabel(safety, anchor="w")
        self.status_bar.pack(side="left", fill="x", expand=True, padx=(16, 0))

    # ------------------------------------------------------------------- body

    def _build_body(self) -> None:
        self.tabs = ctk.CTkTabview(self, fg_color=BG_DARK)
        self.tabs.pack(fill="both", expand=True, padx=10, pady=8)
        self.tabs.add("Gestures")
        self.tabs.add("Calibration")

        self._build_gestures_tab(self.tabs.tab("Gestures"))
        self._build_calibration_tab(self.tabs.tab("Calibration"))

    def _build_gestures_tab(self, parent) -> None:
        # Make the tab content actually fill so the scroll area has a real height.
        parent.grid_rowconfigure(0, weight=1)
        parent.grid_columnconfigure(0, weight=1)

        grid = ctk.CTkScrollableFrame(parent, fg_color=BG_DARK)
        grid.grid(row=0, column=0, sticky="nsew")
        for col in range(COLUMNS):
            grid.grid_columnconfigure(col, weight=1, uniform="gesture")

        self.buttons: dict[str, ctk.CTkButton] = {}
        for group in self.hand.presets.get("groups", []):
            next_row = grid.grid_size()[1]
            ctk.CTkLabel(
                grid, text=group["name"], font=ctk.CTkFont(size=17, weight="bold"),
                anchor="w", justify="left",
            ).grid(
                row=next_row, column=0, columnspan=COLUMNS,
                sticky="ew", padx=8, pady=(18, 8),
            )

            for i, name in enumerate(group["items"]):
                spec = self.hand.presets.get("poses", {}).get(name) \
                    or self.hand.presets.get("animations", {}).get(name)
                if spec is None:
                    continue
                row, col = next_row + 1 + i // COLUMNS, i % COLUMNS
                btn = ctk.CTkButton(
                    grid, text=spec["label"], height=GESTURE_H,
                    corner_radius=12, font=ctk.CTkFont(size=16),
                    anchor="center",
                    fg_color="#3A3B42", hover_color="#45464D",
                    command=lambda n=name, s=spec: self._trigger(n, s),
                )
                btn.grid(row=row, column=col, sticky="ew", padx=6, pady=6)
                self.buttons[name] = btn

    def _build_calibration_tab(self, parent) -> None:
        parent.grid_rowconfigure(0, weight=1)
        parent.grid_columnconfigure(0, weight=1)
        panel = ctk.CTkScrollableFrame(parent, fg_color=BG_DARK)
        panel.grid(row=0, column=0, sticky="nsew")

        ctk.CTkLabel(
            panel, text="Middle position offsets per servo (degrees)",
            font=ctk.CTkFont(size=17, weight="bold"),
        ).pack(anchor="w", padx=8, pady=(8, 12))

        self.cal_vars: dict[int, tk.DoubleVar] = {}
        self.cal_labels: dict[int, ctk.CTkLabel] = {}

        for i, sid in enumerate(SERVO_IDS):
            finger = FINGERS[i // 2]
            row = ctk.CTkFrame(panel, fg_color="transparent")
            row.pack(fill="x", pady=6, padx=8)
            ctk.CTkLabel(row, text=f"Servo {sid} ({finger})", width=160, anchor="w",
                         font=ctk.CTkFont(size=14)).pack(side="left")
            var = tk.DoubleVar(value=self.hand.get_middle_pos()[sid])
            self.cal_vars[sid] = var
            ctk.CTkSlider(
                row, from_=-45, to=45, number_of_steps=180, variable=var, width=380,
                command=lambda v, s=sid: self._on_cal_change(s, v),
            ).pack(side="left", padx=12)
            lbl = ctk.CTkLabel(row, text=f"{var.get():+.0f}°", width=60)
            lbl.pack(side="left")
            self.cal_labels[sid] = lbl

        ctk.CTkButton(
            panel, text="Save Calibration to JSON", command=self._save_calibration,
            width=240, height=40, fg_color="#3A3B42", hover_color="#45464D",
        ).pack(anchor="w", padx=8, pady=(18, 6))

        ctk.CTkLabel(panel, text="Live finger test",
                     font=ctk.CTkFont(size=15, weight="bold")).pack(anchor="w", padx=8, pady=(18, 6))
        test = ctk.CTkFrame(panel, fg_color="transparent")
        test.pack(anchor="w", padx=8)
        for f_idx, finger in enumerate(FINGERS):
            ctk.CTkButton(test, text=f"{finger} curl", width=130, height=40,
                          fg_color="#3A3B42", hover_color="#45464D",
                          command=lambda fi=f_idx: self._test_finger(fi)).pack(side="left", padx=4)

    # --------------------------------------------------------------- actions

    def _refresh_ports(self) -> None:
        ports = []
        try:
            from serial.tools import list_ports

            ports = [p.device for p in list_ports.comports()]
        except Exception:
            ports = []
        if not ports:
            ports = ["COM7" if sys.platform == "win32" else "/dev/ttyACM0"]
        self.port_menu.configure(values=ports)
        if self.port_var.get() not in ports:
            self.port_var.set(ports[0])

    def _toggle_connect(self) -> None:
        if self.hand.is_connected:
            self.hand.disconnect()
            self.connect_btn.configure(text="Connect")
            self.sim_var.set(True)
            self._set_status("Disconnected")
        else:
            self.sim_var.set(False)
            self._toggle_sim()
            ok = self.hand.connect(self.port_var.get())
            self.connect_btn.configure(text="Disconnect" if ok else "Connect")
            if ok:
                try:
                    self.hand.enable_torque()
                except Exception:
                    pass

    def _toggle_sim(self) -> None:
        self.hand.enable_simulation(self.sim_var.get())

    def _relax(self) -> None:
        self._stop_animation()
        self.hand.disable_torque()

    def _stop_animation(self) -> None:
        self.hand.stop_animation()
        self._highlight(None)

    def _trigger(self, name: str, spec: dict) -> None:
        try:
            if spec["type"] == "pose":
                self._stop_animation()
                self.hand.set_deltas(merged_deltas(spec), self.speed.get())
            else:
                self.hand.play(
                    spec["steps"], spec.get("speed", self.speed.get()),
                    loop=spec.get("loop", False),
                )
            self._highlight(name)
        except Exception as exc:
            messagebox.showerror("Motion failed", str(exc))

    def _test_finger(self, f_idx: int) -> None:
        from hand_controller import flex_deltas

        finger = FINGERS[f_idx]
        self._stop_animation()
        self._highlight(None)
        self.hand.set_deltas(flex_deltas({finger: 70.0}), self.speed.get())

    def _on_cal_change(self, sid: int, value: float) -> None:
        self.cal_labels[sid].configure(text=f"{float(value):+.0f}°")
        pos = self.hand.get_middle_pos()
        pos[sid] = float(value)
        self.hand.set_middle_pos(pos)

    def _save_calibration(self) -> None:
        self.hand.save_presets()
        self._set_status("Calibration saved to presets.json")

    # ------------------------------------------------------------- ui feedback

    def _highlight(self, name: str | None) -> None:
        for n, btn in self.buttons.items():
            active = n == name
            btn.configure(
                fg_color=ACCENT if active else "#3A3B42",
                hover_color="#F76707" if active else "#45464D",
            )
        if name is None:
            return
        self._schedule_anim_watch()

    def _schedule_anim_watch(self) -> None:
        """Keep Stop highlight honest while a (possibly looping) animation runs."""
        if self._after_id:
            self.after_cancel(self._after_id)
        def watch():
            if not self.hand.animating:
                self._highlight(None)
            else:
                self._after_id = self.after(150, watch)
        self._after_id = self.after(150, watch)

    def _on_controller_status(self, msg: str) -> None:
        """Called from worker threads - only enqueue, never touch Tk from here."""
        self._status_queue.put(msg)

    def _drain_status_queue(self) -> None:
        try:
            while True:
                msg = self._status_queue.get_nowait()
                if msg == "__anim_done__":
                    self._highlight(None)
                    self._after_id = self.after(150, self._drain_status_queue)
                    return
                self._set_status(msg)
        except queue.Empty:
            pass
        self._after_id = self.after(100, self._drain_status_queue)

    def _set_status(self, msg: str) -> None:
        self.status_bar.configure(text=msg)

    def _on_close(self) -> None:
        try:
            self.hand.disconnect()
        finally:
            self.destroy()


def main() -> None:
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
