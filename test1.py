from labjack import ljm
import time
import sys


class SingleAxisAB5Controller:
    """
    LabJack T7-Pro -> Nanomotion AB5 (single axis) helper

    Your wiring (per your notes):
      - Enable relay input:  LabJack FIO4 -> Relay IN
      - Relay contacts:      COM -> AB5 Pin 24 (Enable), NO -> AB5 Pin 2 (GND)
      - Velocity command:    LabJack DAC0 -> AB5 Pin 1, LabJack GND -> AB5 Pin 14
      - Fault input:         AB5 Fault -> LabJack FIO2 (assumed), active-low

    Notes:
      - Many relay modules are ACTIVE-LOW on IN (IN=0 energizes relay).
      - Leaving AB5 Enable floating when relay is off may or may not be OK; you’ve observed it works.
      - This script assumes AB5 velocity command is 0–5 V (T7 DAC0). If AB5 expects 0–10 or ±10,
        you will need external scaling (TDAC / amplifier) or a different mapping.
    """

    # Digital line assignments (match your wiring)
    ENABLE_DO = "FIO4"
    ESTOP_DO = "FIO1"   # Only if actually wired/used; otherwise left untouched
    FAULT_DI = "FIO2"   # Only if actually wired/used

    # Relay input polarity (set this once and everything becomes unambiguous)
    # If your relay LED + AB5 ENABLE LED turn ON when LabJack output is LOW, keep ACTIVE_LOW = True.
    RELAY_INPUT_ACTIVE_LOW = False

    # Fault polarity
    FAULT_ACTIVE_LOW = True

    def __init__(self):
        self.handle = ljm.openS("T7", "ANY", "ANY")
        info = ljm.getHandleInfo(self.handle)
        print("Connected to LabJack T7-Pro")
        print(f"Serial Number: {info[2]}")

        self._setup_io()

    def _setup_io(self):
        # Put outputs in a known safe state immediately
        self.set_velocity(0.0)
        self.disable()

        # If E-Stop line is used and active-low, safest is deassert it (HIGH) at startup.
        # If it’s not wired, leaving it alone also avoids surprises.
        try:
            ljm.eWriteName(self.handle, self.ESTOP_DO, 1)
        except Exception:
            pass

        print("Initialized: velocity=0.0 V, AB5 disabled (relay OFF)")

    def _relay_on_level(self) -> int:
        return 0 if self.RELAY_INPUT_ACTIVE_LOW else 1

    def _relay_off_level(self) -> int:
        return 1 if self.RELAY_INPUT_ACTIVE_LOW else 0

    def set_velocity(self, voltage: float):
        """Command velocity via DAC0 (clamped 0–5 V)."""
        v = max(0.0, min(5.0, float(voltage)))
        ljm.eWriteName(self.handle, "DAC0", v)

    def enable(self):
        """
        AB5 enable via relay:
          - Relay energized closes COM->NO, shorting AB5 Enable (Pin 24) to GND (Pin 2).
        """
        ljm.eWriteName(self.handle, self.ENABLE_DO, self._relay_on_level())
        print("✓ AB5 ENABLED (relay energized)")

    def disable(self):
        """Disable AB5 (relay released)."""
        ljm.eWriteName(self.handle, self.ENABLE_DO, self._relay_off_level())
        print("✓ AB5 DISABLED (relay released)")

    def emergency_stop(self):
        """Immediate stop: velocity=0, disable AB5, optionally assert E-stop."""
        print("⚠ EMERGENCY STOP!")
        try:
            self.set_velocity(0.0)
            time.sleep(0.02)
        finally:
            try:
                self.disable()
            except Exception:
                pass

        # Only if you really wired an E-stop input to AB5 and know its polarity.
        # Many systems are active-low. If yours is different, change this.
        try:
            ljm.eWriteName(self.handle, self.ESTOP_DO, 0)
        except Exception:
            pass

    def check_fault(self) -> bool:
        """Return True if a fault is detected (assumes fault is active-low by default)."""
        try:
            s = ljm.eReadName(self.handle, self.FAULT_DI)
        except Exception:
            # If fault line isn't wired, treat as no-fault
            return False

        if self.FAULT_ACTIVE_LOW:
            return float(s) == 0.0
        return float(s) == 1.0

    def get_status(self):
        v = float(ljm.eReadName(self.handle, "DAC0"))
        # This is the commanded output level, not a guarantee of relay contact state,
        # but good enough for operator feedback.
        enable_cmd = float(ljm.eReadName(self.handle, self.ENABLE_DO))
        enabled = (enable_cmd == self._relay_on_level())
        fault = self.check_fault()

        return {
            "velocity_command_v": v,
            "velocity_est_mm_per_sec": v * 27.5,  # rough placeholder
            "enabled": enabled,
            "fault": fault,
            "enable_cmd_level": enable_cmd,
        }

    def print_status(self):
        st = self.get_status()
        print("\n" + "=" * 60)
        print("AXIS 1 STATUS")
        print("=" * 60)
        print(f"Velocity Command: {st['velocity_command_v']:6.2f} V")
        print(f"Est. Velocity:    {st['velocity_est_mm_per_sec']:6.1f} mm/s (rough)")
        print(f"Enable CMD:       {int(st['enable_cmd_level'])}  "
              f"(relay {'ACTIVE-LOW' if self.RELAY_INPUT_ACTIVE_LOW else 'ACTIVE-HIGH'})")
        print(f"Enabled:          {'YES' if st['enabled'] else 'NO'}")
        print(f"Fault:            {'⚠ FAULT!' if st['fault'] else '✓ OK'}")
        print("=" * 60 + "\n")

    def safe_shutdown(self):
        """Always leave things in a safe state and close the handle."""
        print("\nInitiating safe shutdown...")
        try:
            self.set_velocity(0.0)
            time.sleep(0.2)
            self.disable()
            time.sleep(0.1)
        finally:
            try:
                ljm.close(self.handle)
            except Exception:
                pass
        print("✓ Shutdown complete (velocity=0, relay OFF)")


def wait_with_fault_monitor(controller: SingleAxisAB5Controller, seconds: float, poll_s: float = 0.1):
    """Sleep while checking faults; triggers E-stop on fault."""
    steps = max(1, int(seconds / poll_s))
    for _ in range(steps):
        if controller.check_fault():
            print("\n⚠ FAULT DETECTED!")
            controller.emergency_stop()
            controller.print_status()
            raise RuntimeError("AB5 fault detected")
        time.sleep(poll_s)


if __name__ == "__main__":
    print("=" * 70)
    print("AB5 Single Axis Controller - Interactive Test (Fixed for FIO4 relay)")
    print("=" * 70)

    controller = SingleAxisAB5Controller()

    try:
        print("\n--- INITIAL STATUS CHECK ---")
        controller.print_status()

        if controller.check_fault():
            print("⚠ ERROR: Fault detected at startup!")
            print("Check: motor cable, 24V supply, AB5 LEDs, interlocks.")
            sys.exit(1)

        input("Press Enter to continue with Test 1 (slow forward)...")

        # TEST 1: Slow forward (no reverse assumptions)
        print("\n--- TEST 1: SLOW FORWARD (1.0V) ---")
        print("Duration: 3 seconds")
        input("Press Enter to start (Ctrl+C to stop)...")

        controller.enable()
        time.sleep(0.3)

        print("Moving...")
        controller.set_velocity(1.0)
        wait_with_fault_monitor(controller, seconds=3.0, poll_s=0.1)

        print("Stopping...")
        controller.set_velocity(0.0)
        time.sleep(0.3)
        controller.disable()

        print("✓ Test 1 complete")
        controller.print_status()

        time.sleep(1)
        input("Press Enter for Test 2 (medium forward)...")

        # TEST 2: Medium forward
        print("\n--- TEST 2: MEDIUM FORWARD (3.0V) ---")
        print("Duration: 2 seconds")
        input("Press Enter to start...")

        controller.enable()
        time.sleep(0.3)

        print("Moving forward...")
        controller.set_velocity(3.0)
        wait_with_fault_monitor(controller, seconds=2.0, poll_s=0.1)

        print("Stopping...")
        controller.set_velocity(0.0)
        time.sleep(0.3)
        controller.disable()

        print("✓ Test 2 complete")
        controller.print_status()

        time.sleep(1)
        input("Press Enter for Test 3 (ramp 0→5→0 forward)...")

        # TEST 3: Ramp 0 -> 5 -> 0 (still forward-only)
        print("\n--- TEST 3: VELOCITY RAMP (0→5V→0) ---")
        input("Press Enter to start...")

        controller.enable()
        time.sleep(0.3)

        print("Ramping up...")
        for v10 in range(0, 51, 5):  # 0,0.5,...5.0
            v = v10 / 10.0
            controller.set_velocity(v)
            print(f"  {v:0.1f} V", end="\r")
            wait_with_fault_monitor(controller, seconds=0.3, poll_s=0.1)

        print("\nHolding at 5.0V...")
        wait_with_fault_monitor(controller, seconds=2.0, poll_s=0.1)

        print("Ramping down...")
        for v10 in range(50, -1, -5):
            v = v10 / 10.0
            controller.set_velocity(v)
            print(f"  {v:0.1f} V", end="\r")
            wait_with_fault_monitor(controller, seconds=0.3, poll_s=0.1)

        print("\nStopping...")
        controller.set_velocity(0.0)
        time.sleep(0.3)
        controller.disable()

        print("✓ Test 3 complete")
        controller.print_status()

        print("\n" + "=" * 70)
        print("ALL TESTS COMPLETED (forward-only).")
        print("=" * 70)
        print("\nIf you need reverse, we must confirm AB5's direction scheme:")
        print("- separate DIR digital input? or")
        print("- centered analog (e.g., 2.5V=0)? or")
        print("- ±10V required (needs external hardware)?")

    except KeyboardInterrupt:
        print("\n\n⚠ INTERRUPTED BY USER")
        controller.emergency_stop()

    except Exception as e:
        print(f"\n\n⚠ ERROR: {e}")
        controller.emergency_stop()

    finally:
        controller.safe_shutdown()

