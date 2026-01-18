from labjack import ljm
import time

class SingleAxisAB5Controller:
    def __init__(self):
        """Initialize with 5V relay module (Active LOW)"""
        self.handle = ljm.openS("T7", "ANY", "ANY")
        
        info = ljm.getHandleInfo(self.handle)
        print(f"Connected to LabJack T7 Pro (SN: {info[2]})")
        print("Using 5V relay module for Enable control")
        
        self._setup_io()
        
    def _setup_io(self):
        """Configure I/O"""
        # DAC for velocity
        ljm.eWriteName(self.handle, "DAC0_RANGE", 10.0)
        
        # FIO4 controls relay (ACTIVE HIGH)
        ljm.eWriteName(self.handle, "FIO4_DIRECTION", 1)
        
        # Initialize DISABLED (LOW = relay off for ACTIVE-HIGH relay)
        ljm.eWriteName(self.handle, "FIO4", 0)  # LOW = disabled
        ljm.eWriteName(self.handle, "DAC0", 0.0)
        
        print("Initialized to safe state (disabled, 0V)")
        print("Relay should be OFF (no click)")
        
    def enable(self):
        """
        Enable motor - ACTIVE HIGH relay

        FIO4 HIGH → Relay energizes → COM connects NO → Pin 24 to GND
        """
        ljm.eWriteName(self.handle, "FIO4", 1)  # HIGH activates relay
        time.sleep(0.2)  # Give relay time to close (mechanical delay)
        print("✓ Motor ENABLED (relay ON)")
        
    def disable(self):
        """
        Disable motor

        FIO4 LOW → Relay de-energizes → COM disconnects → Pin 24 floating
        """
        ljm.eWriteName(self.handle, "FIO4", 0)  # LOW deactivates relay
        time.sleep(0.1)
        print("✓ Motor DISABLED (relay OFF)")
        
    def set_velocity(self, voltage):
        """Set velocity command (-10 to +10V)"""
        voltage = max(-10.0, min(10.0, voltage))
        ljm.eWriteName(self.handle, "DAC0", voltage)
        
    def emergency_stop(self):
        """Emergency stop"""
        print("⚠ EMERGENCY STOP!")
        ljm.eWriteName(self.handle, "DAC0", 0.0)
        time.sleep(0.01)
        ljm.eWriteName(self.handle, "FIO4", 0)  # Relay OFF
        
    def get_status(self):
        """Get status"""
        dac = ljm.eReadName(self.handle, "DAC0")
        fio4 = ljm.eReadName(self.handle, "FIO4")
        
        return {
            'velocity_command_v': dac,
            'velocity_est_mm_per_sec': dac * 27.5,
            'enabled': fio4 == 1,  # Active HIGH: 1=enabled
            'relay_state': 'ON' if fio4 == 1 else 'OFF'
        }
        
    def print_status(self):
        """Print formatted status"""
        status = self.get_status()
        print("\n" + "="*50)
        print("AXIS 1 STATUS")
        print("="*50)
        print(f"Velocity Command:  {status['velocity_command_v']:+6.2f} V")
        print(f"Est. Velocity:     {status['velocity_est_mm_per_sec']:+6.1f} mm/sec")
        print(f"Enabled:           {'YES' if status['enabled'] else 'NO'}")
        print(f"Relay State:       {status['relay_state']}")
        print("="*50 + "\n")
        
    def safe_shutdown(self):
        """Safe shutdown"""
        print("Initiating safe shutdown...")
        self.set_velocity(0.0)
        time.sleep(0.5)
        self.disable()
        ljm.close(self.handle)
        print("✓ Shutdown complete")


# Test program
if __name__ == "__main__":
    print("="*60)
    print("AB5 Single Axis Test - With 5V Relay Module")
    print("="*60)
    print("\nYou should hear relay clicks during this test!")
    print("Motor cable must be connected.\n")
    
    controller = SingleAxisAB5Controller()
    
    try:
        print("--- RELAY & ENABLE TEST ---")
        print("Watch AB5 Enable LED and listen for relay clicks:\n")
        
        for i in range(3):
            print(f"Cycle {i+1}/3:")
            
            controller.enable()
            print("  → Should hear: CLICK")
            print("  → Enable LED: GREEN")
            controller.print_status()
            time.sleep(2)
            
            controller.disable()
            print("  → Should hear: CLICK")
            print("  → Enable LED: ORANGE")
            controller.print_status()
            time.sleep(2)
        
        print("✓ Relay test complete!")
        
        input("\nPress Enter for MOTION test (1V slow)...")
        
        print("\n--- FIRST MOTION TEST ---")
        print("Motor will move at 1V for 3 seconds")
        print("BE READY TO HIT Ctrl+C!\n")
        
        input("Press Enter to start...")
        
        controller.enable()
        time.sleep(0.5)
        
        print("Moving...")
        controller.set_velocity(1.0)
        
        for i in range(30):
            print(f"  {i/10:.1f} sec", end="\r")
            time.sleep(0.1)
        
        print("\nStopping...")
        controller.set_velocity(0.0)
        time.sleep(0.5)
        controller.disable()
        
        print("\n✓ Motion test complete!")
        print("\nDid the motor move? (y/n)")
        response = input()
        
        if response.lower() == 'y':
            print("\n🎉 SUCCESS! System is working!")
            print("\nNext steps:")
            print("1. Motor conditioning (8 hours)")
            print("2. Set_Offset calibration")
            print("3. Add Axis 2")
            print("4. Implement EPICS IOC")
        
    except KeyboardInterrupt:
        print("\n⚠ Interrupted by user")
        controller.emergency_stop()
        
    finally:
        controller.safe_shutdown()
