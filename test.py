from labjack import ljm
import time

class SingleAxisAB5Controller:
    def __init__(self):
        """Initialize LabJack T7 Pro for single-axis AB5 control"""
        self.handle = ljm.openS("T7", "ANY", "ANY")
        
        info = ljm.getHandleInfo(self.handle)
        print(f"Connected to LabJack T7 Pro")
        print(f"Serial Number: {info[2]}")
        
        self._setup_io()
        
    def _setup_io(self):
        """Configure I/O channels for Axis 1"""
        # Note: T7 DAC0 outputs 0-5V. For ±10V, use external amplifier or TDAC module.
        print("DAC0 ready (0-5V range)")

        # Configure digital I/O (T7: writing to FIO# sets it as output automatically)
        # FIO0: Enable output, FIO1: E-Stop output, FIO2: Fault input
        print("Digital I/O configured (FIO0=Enable, FIO1=E-Stop, FIO2=Fault)")
        
        # Initialize to safe state
        self.disable()
        self.set_velocity(0.0)
        print("Initialized to safe state (disabled, 0V)")
        
    def set_velocity(self, voltage):
        """
        Set velocity command voltage

        Args:
            voltage: 0 to 5V (T7 DAC range)
                    For ±10V output, use TDAC module or external amplifier
                    Approx 25-30 mm/sec per volt (see manual Fig 6, p30)

        Example:
            set_velocity(0.0)   # Stop (but motor still energized!)
            set_velocity(1.0)   # Slow motion ~25-30 mm/sec
            set_velocity(2.5)   # Medium speed
            set_velocity(5.0)   # Maximum (T7 DAC limit)
        """
        voltage = max(0.0, min(5.0, voltage))  # Clamp to 0-5V (T7 DAC range)
        ljm.eWriteName(self.handle, "DAC0", voltage)
        
    def enable(self):
        """
        Enable motor (active LOW logic)
        
        WARNING: Motor begins consuming power immediately, even at 0V!
        This is the AB5's "zero dead zone" feature.
        Monitor temperature and follow EOP limits (manual section 5.2)
        """
        ljm.eWriteName(self.handle, "FIO4", 0)  # LOW = enabled
        print("✓ Motor ENABLED (consuming power even at 0V)")
        
    def disable(self):
        """
        Disable motor
        
        Motor stops consuming power and begins cooling.
        Use this for thermal management between moves.
        """
        ljm.eWriteName(self.handle, "FIO4", 1)  # HIGH = disabled
        print("✓ Motor DISABLED (cooling)")
        
    def emergency_stop(self):
        """Emergency stop - immediately disable and zero velocity"""
        print("⚠ EMERGENCY STOP!")
        ljm.eWriteName(self.handle, "DAC0", 0.0)
        time.sleep(0.01)
        ljm.eWriteName(self.handle, "FIO4", 1)
        
        # Optional: activate hardware E-Stop if wired
        ljm.eWriteName(self.handle, "FIO1", 0)
        
    def check_fault(self):
        """
        Check fault status
        
        Returns:
            True if fault detected (over-temp, over-voltage, etc.)
            
        Fault causes:
            - Over temperature (>100°C computed)
            - Over voltage
            - Motor interlock failure
        """
        # Fault is active LOW (pulled low when fault occurs)
        fault_state = ljm.eReadName(self.handle, "FIO2")
        return fault_state == 0
        
    def get_status(self):
        """Get current system status"""
        velocity_cmd = ljm.eReadName(self.handle, "DAC0")
        enabled = ljm.eReadName(self.handle, "FIO4") == 0
        fault = self.check_fault()
        
        status = {
            'velocity_command_v': velocity_cmd,
            'velocity_est_mm_per_sec': velocity_cmd * 27.5,  # Rough estimate
            'enabled': enabled,
            'fault': fault
        }
        
        return status
        
    def print_status(self):
        """Print formatted status"""
        status = self.get_status()
        print("\n" + "="*50)
        print("AXIS 1 STATUS")
        print("="*50)
        print(f"Velocity Command: {status['velocity_command_v']:+6.2f} V")
        print(f"Est. Velocity:    {status['velocity_est_mm_per_sec']:+6.1f} mm/sec")
        print(f"Enabled:          {'YES' if status['enabled'] else 'NO'}")
        print(f"Fault:            {'⚠ FAULT!' if status['fault'] else '✓ OK'}")
        print("="*50 + "\n")
        
    def safe_shutdown(self):
        """Safe shutdown sequence"""
        print("\nInitiating safe shutdown...")
        self.set_velocity(0.0)
        time.sleep(0.5)
        self.disable()
        ljm.close(self.handle)
        print("✓ Shutdown complete")


# Interactive test program
if __name__ == "__main__":
    print("="*60)
    print("AB5 Single Axis Controller - Interactive Test")
    print("="*60)
    
    controller = SingleAxisAB5Controller()
    
    try:
        # Initial status check
        print("\n--- INITIAL STATUS CHECK ---")
        controller.print_status()
        
        if controller.check_fault():
            print("⚠ ERROR: Fault detected at startup!")
            print("Check:")
            print("  - Motor cable connected?")
            print("  - 24V power supply on?")
            print("  - Driver LEDs: Power should be GREEN")
            exit(1)
        
        input("Press Enter to continue with first motion test...")
        
        # Test 1: Very slow motion
        print("\n--- TEST 1: SLOW MOTION (1V ~25-30 mm/sec) ---")
        print("Duration: 3 seconds")
        input("Press Enter to start (be ready to hit Ctrl+C to stop)...")
        
        controller.enable()
        time.sleep(0.5)
        
        print("Moving...")
        controller.set_velocity(1.0)
        
        # Monitor for faults
        for i in range(30):
            if controller.check_fault():
                print("\n⚠ FAULT DETECTED!")
                controller.emergency_stop()
                controller.print_status()
                exit(1)
            time.sleep(0.1)
        
        print("Stopping...")
        controller.set_velocity(0.0)
        time.sleep(0.5)
        controller.disable()
        
        print("✓ Test 1 complete")
        controller.print_status()
        
        time.sleep(2)
        input("Press Enter for Test 2: Medium speed...")
        
        # Test 2: Medium speed
        print("\n--- TEST 2: MEDIUM SPEED (3V ~75-90 mm/sec) ---")
        print("Duration: 2 seconds forward, 2 seconds reverse")
        
        controller.enable()
        time.sleep(0.5)
        
        # Forward
        print("Moving forward...")
        controller.set_velocity(3.0)
        for i in range(20):
            if controller.check_fault():
                print("\n⚠ FAULT DETECTED!")
                controller.emergency_stop()
                exit(1)
            time.sleep(0.1)
        
        # Reverse
        print("Reversing...")
        controller.set_velocity(-3.0)
        for i in range(20):
            if controller.check_fault():
                print("\n⚠ FAULT DETECTED!")
                controller.emergency_stop()
                exit(1)
            time.sleep(0.1)
        
        # Stop
        print("Stopping...")
        controller.set_velocity(0.0)
        time.sleep(0.5)
        controller.disable()
        
        print("✓ Test 2 complete")
        controller.print_status()
        
        time.sleep(2)
        input("Press Enter for Test 3: Ramp test...")
        
        # Test 3: Velocity ramp
        print("\n--- TEST 3: VELOCITY RAMP (0→5V→0) ---")
        
        controller.enable()
        time.sleep(0.5)
        
        # Ramp up
        print("Ramping up...")
        for v in range(0, 51, 5):  # 0, 0.5, 1.0, ... 5.0V
            voltage = v / 10.0
            controller.set_velocity(voltage)
            print(f"  {voltage:.1f}V", end="\r")
            time.sleep(0.3)
            
            if controller.check_fault():
                print("\n⚠ FAULT DETECTED!")
                controller.emergency_stop()
                exit(1)
        
        print("\nHolding at 5V...")
        time.sleep(2.0)
        
        # Ramp down
        print("Ramping down...")
        for v in range(50, -1, -5):
            voltage = v / 10.0
            controller.set_velocity(voltage)
            print(f"  {voltage:.1f}V", end="\r")
            time.sleep(0.3)
        
        print("\nStopping...")
        controller.set_velocity(0.0)
        time.sleep(0.5)
        controller.disable()
        
        print("✓ Test 3 complete")
        controller.print_status()
        
        print("\n" + "="*60)
        print("ALL TESTS PASSED!")
        print("="*60)
        print("\nNext steps:")
        print("1. Motor conditioning (8 hours, see manual Section 4.2)")
        print("2. Set_Offset calibration (see manual Section 3.2)")
        print("3. Add second axis when ready")
        
    except KeyboardInterrupt:
        print("\n\n⚠ INTERRUPTED BY USER")
        controller.emergency_stop()
        
    except Exception as e:
        print(f"\n\n⚠ ERROR: {e}")
        controller.emergency_stop()
        
    finally:
        controller.safe_shutdown()
