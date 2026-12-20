#!/usr/bin/env python3
import serial
import time
import sys
import termios
import select

PORT = "/dev/ttyACM1"
BAUD = 1500000

# ========== Two independent motor speeds (revolutions per second) ==========
SPEED_M3 = 10.0    # Motor3 speed
SPEED_M4 = 15.0    # Motor4 speed
LOOP_INTERVAL = 0.015   # Control loop time interval (seconds)
KEY_TIMEOUT = 0.15      # Timeout in seconds: auto‑stop after key release
# =========================================================================

STEP_M3 = SPEED_M3 * LOOP_INTERVAL
STEP_M4 = SPEED_M4 * LOOP_INTERVAL


def send_cmd(ser, addr, cmd):
    """Send command over serial to target motor address, read response"""
    line = f"{addr}:{cmd}\n"
    ser.reset_input_buffer()
    ser.write(line.encode())
    ser.flush()
    time.sleep(0.006)
    return ser.read_all().decode("ascii", errors="ignore")


def parse_status(text):
    """Parse serial STATUS reply, extract position and speed values"""
    pos, spd = None, None
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("position:"):
            try:
                pos = float(line.split(":")[1].strip().split()[0])
            except:
                pass
        elif line.startswith("speed:"):
            try:
                spd = float(line.split(":")[1].strip().split()[0])
            except:
                pass
    return pos, spd


def init_keyboard():
    """Configure stdin for non‑blocking raw keyboard input (Linux termios)"""
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    new = old.copy()
    new[3] &= ~(termios.ICANON | termios.ECHO)
    new[6][termios.VMIN] = 0
    new[6][termios.VTIME] = 0
    termios.tcsetattr(fd, termios.TCSANOW, new)
    return fd, old


def restore_keyboard(fd, old):
    """Restore original terminal keyboard settings before program exit"""
    termios.tcsetattr(fd, termios.TCSANOW, old)


def key_available(fd):
    """Check if keyboard key input is waiting to be read (non‑blocking)"""
    return select.select([sys.stdin], [], [], 0)[0]


class Motor:
    """Class for controlling one motor instance"""
    def __init__(self, addr, step):
        self.addr = addr                 # Motor ID / bus address
        self.step = step                 # Position increment per control loop
        self.target_pos = 0.0            # Target position setpoint
        self.current_step = 0.0          # Active movement step (+ forward /‑ backward /0 stop)
        self.last_key_time = 0           # Timestamp when last movement key was pressed
        self.last_pos_sent = -999        # Last position value sent over serial
        self.actual_pos = None           # Real‑time position read back from motor
        self.actual_spd = None           # Real‑time speed read back from motor

    def update_direction(self, direction, now):
        """Set movement direction: 1 = Clockwise(CW), ‑1 = Counter‑Clockwise(CCW), 0 = stop"""
        self.current_step = self.step * direction
        self.last_key_time = now

    def stop(self):
        """Immediately halt this motor movement"""
        self.current_step = 0.0
        self.last_key_time = 0

    def tick(self, ser, now):
        """Run one control update cycle for this motor, called every loop interval"""
        # Auto stop if key‑release timeout has elapsed
        if self.current_step != 0 and now - self.last_key_time > KEY_TIMEOUT:
            self.current_step = 0.0

        # Advance target position by current movement step
        self.target_pos += self.current_step

        # Only send serial position command if target changed enough
        if abs(self.target_pos - self.last_pos_sent) > 0.001:
            send_cmd(ser, self.addr, f"POS={self.target_pos:.6f}")
            self.last_pos_sent = self.target_pos

        # Query motor for live status feedback
        status = send_cmd(ser, self.addr, "STATUS")
        self.actual_pos, self.actual_spd = parse_status(status)


def main():
    ser = serial.Serial(PORT, BAUD, timeout=0.05)
    time.sleep(0.25)

    # Initialize two motor objects with their respective step sizes
    m3 = Motor(3, STEP_M3)
    m4 = Motor(4, STEP_M4)

    for m in [m3, m4]:
        send_cmd(ser, m.addr, "MODE=0")
        time.sleep(0.15)
        send_cmd(ser, m.addr, "MODE=3")
        time.sleep(0.15)

    fd, old_term = init_keyboard()

    print("=== Dual‑motor independent speed control ===")
    print(f"Motor3(ID=3):  speed {SPEED_M3} rps  |  j=CW  k=CCW  l=Stop")
    print(f"Motor4(ID=4):  speed {SPEED_M4} rps  |  b=CW  n=CCW  m=Stop")
    print("q = Quit program\n")
    print(f"{'Motor3 Pos':>10}  {'Motor4 Pos':>10}")
    print("-" * 25)

    try:
        while True:
            t0 = time.time()
            now = time.time()

            # Non‑blocking read keyboard key
            if key_available(fd):
                raw = sys.stdin.read(1)
                if raw:
                    key = raw.lower()
                    if key == "q":
                        break
                    # Motor 3 key mappings
                    elif key == "j":
                        m3.update_direction(1, now)
                    elif key == "k":
                        m3.update_direction(-1, now)
                    elif key == "l":
                        m3.stop()
                    # Motor 4 key mappings
                    elif key == "b":
                        m4.update_direction(1, now)
                    elif key == "n":
                        m4.update_direction(-1, now)
                    elif key == "m":
                        m4.stop()

            # Run control update for both motors
            m3.tick(ser, now)
            m4.tick(ser, now)

            # Format and print real‑time position status
            p3 = f"{m3.actual_pos:+.3f}" if m3.actual_pos is not None else "   --   "
            p4 = f"{m4.actual_pos:+.3f}" if m4.actual_pos is not None else "   --   "
            print(f"\r{p3}    {p4}", end="", flush=True)

            # Enforce fixed control loop period
            dt = time.time() - t0
            if dt < LOOP_INTERVAL:
                time.sleep(LOOP_INTERVAL - dt)

    finally:
        restore_keyboard(fd, old_term)
        # Stop both motors on program exit, set operating mode to 0
        for m in [m3, m4]:
            send_cmd(ser, m.addr, "MODE=0")
        ser.close()
        print("\n\nBoth motors stopped, operating mode set to 0")


if __name__ == "__main__":
    main()
