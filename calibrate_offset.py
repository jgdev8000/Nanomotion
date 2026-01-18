#!/usr/bin/env python3
"""
AB5 Set_Offset Calibration Script
Short Pin 19 to GND while this script is running to set zero point.
Press Ctrl+C at any time to abort.
"""
from labjack import ljm
import time

# ACTIVE-HIGH relay: 1=on, 0=off
RELAY_ON = 1
RELAY_OFF = 0

handle = None

def safe_shutdown():
    global handle
    if handle:
        try:
            ljm.eWriteName(handle, "DAC0", 0.0)
            ljm.eWriteName(handle, "FIO4", RELAY_OFF)
            print("\n** Motor disabled, DAC0=0V **")
        except:
            pass
        try:
            ljm.close(handle)
        except:
            pass

try:
    print("=" * 50)
    print("AB5 SET_OFFSET CALIBRATION")
    print("=" * 50)

    handle = ljm.openS("T7", "ANY", "ANY")
    info = ljm.getHandleInfo(handle)
    print(f"Connected to LabJack T7 (SN: {info[2]})")

    # Set DAC0 to zero voltage (with small offset compensation)
    ZERO_VOLTAGE = 0.005  # Compensate for DAC offset

    print(f"\nSetting DAC0 = {ZERO_VOLTAGE:.3f} V (zero point)")
    ljm.eWriteName(handle, "DAC0", ZERO_VOLTAGE)
    ljm.eWriteName(handle, "FIO4", RELAY_OFF)
    time.sleep(0.5)

    print("\nEnabling motor...")
    ljm.eWriteName(handle, "FIO4", RELAY_ON)
    time.sleep(0.5)

    print("\n" + "=" * 50)
    print("READY FOR CALIBRATION")
    print("=" * 50)
    print(f"\nDAC0 is outputting {ZERO_VOLTAGE:.3f} V")
    print("\n>>> SHORT PIN 19 TO GND NOW <<<")
    print("\n(Momentary short - just touch and release)")

    input("\nPress Enter AFTER you have shorted Pin 19...")

    print("\nCalibration should be set. Testing...")
    print("Motor should NOT be moving now.\n")
    time.sleep(2)

    response = input("Is motor stopped? (y/n): ")

    if response.lower() == 'y':
        print("\n" + "=" * 50)
        print("CALIBRATION SUCCESSFUL")
        print("=" * 50)
        print(f"\nZero point set to {ZERO_VOLTAGE:.3f} V")
        print("Now testing motion...\n")

        input("Press Enter to test forward motion (0.5V above zero)...")
        ljm.eWriteName(handle, "DAC0", ZERO_VOLTAGE + 0.5)
        print("DAC0 = 0.505 V - motor should move forward")
        time.sleep(2)

        print("Returning to zero...")
        ljm.eWriteName(handle, "DAC0", ZERO_VOLTAGE)
        time.sleep(1)

        print("\nMotion test complete.")
    else:
        print("\nCalibration may not have worked.")
        print("Try:")
        print("  1. Hold Pin 19 to GND longer")
        print("  2. Adjust ZERO_VOLTAGE in this script")
        print("  3. Check Pin 19 connection")

except KeyboardInterrupt:
    print("\n\n** ABORTED BY USER **")

except Exception as e:
    print(f"\n** ERROR: {e} **")

finally:
    safe_shutdown()
