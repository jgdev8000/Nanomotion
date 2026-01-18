#!/usr/bin/env python3
"""
Safe interactive test for Nanomotion AB5 with LabJack T7-Pro
Press Ctrl+C at any time to stop and disable motor
"""
from labjack import ljm
import time
import sys

# Relay is ACTIVE-HIGH: FIO4=1 enables, FIO4=0 disables
RELAY_ON = 1
RELAY_OFF = 0

handle = None

def safe_shutdown():
    """Emergency shutdown - always call this"""
    global handle
    if handle:
        try:
            ljm.eWriteName(handle, "DAC0", 0.0)
            ljm.eWriteName(handle, "FIO4", RELAY_OFF)
            print("\n** MOTOR STOPPED AND DISABLED **")
        except:
            pass
        try:
            ljm.close(handle)
        except:
            pass

def get_status():
    dac = ljm.eReadName(handle, "DAC0")
    fio4 = int(ljm.eReadName(handle, "FIO4"))
    enabled = fio4 == RELAY_ON
    return dac, enabled

def print_status():
    dac, enabled = get_status()
    print(f"  DAC0: {dac:.3f}V | Relay: {'ON (enabled)' if enabled else 'OFF (disabled)'}")

try:
    print("=" * 50)
    print("SAFE TEST - Ctrl+C to stop at any time")
    print("=" * 50)

    # Connect
    handle = ljm.openS("T7", "ANY", "ANY")
    info = ljm.getHandleInfo(handle)
    print(f"Connected to LabJack T7 (SN: {info[2]})")

    # Set safe initial state
    ljm.eWriteName(handle, "DAC0", 0.0)
    ljm.eWriteName(handle, "FIO4", RELAY_OFF)
    print("\nInitial state: DAC0=0V, Relay OFF")
    print_status()

    # Test 1: Enable with 0V - motor should NOT move
    input("\n[TEST 1] Press Enter to ENABLE relay with DAC0=0V (motor should stay still)...")
    ljm.eWriteName(handle, "DAC0", 0.0)  # Ensure 0V
    time.sleep(0.1)
    ljm.eWriteName(handle, "FIO4", RELAY_ON)
    print("Relay ON - motor should NOT be moving")
    print_status()

    response = input("Is motor staying still? (y/n): ")
    if response.lower() != 'y':
        print("Motor moving at 0V - there may be an offset issue. Disabling.")
        safe_shutdown()
        sys.exit(1)

    # Test 2: Small voltage step
    input("\n[TEST 2] Press Enter to set DAC0=0.5V (slow motion)...")
    ljm.eWriteName(handle, "DAC0", 0.5)
    print("DAC0 = 0.5V")
    print_status()
    time.sleep(2)

    input("Press Enter to stop (DAC0=0V)...")
    ljm.eWriteName(handle, "DAC0", 0.0)
    print("Stopped")
    print_status()

    # Test 3: Ramp test
    input("\n[TEST 3] Press Enter for voltage ramp 0->2V->0...")
    print("Ramping up...")
    for v in [0.0, 0.5, 1.0, 1.5, 2.0]:
        ljm.eWriteName(handle, "DAC0", v)
        print(f"  {v:.1f}V", end="\r")
        time.sleep(0.5)

    print("\nHolding at 2V for 2 seconds...")
    time.sleep(2)

    print("Ramping down...")
    for v in [2.0, 1.5, 1.0, 0.5, 0.0]:
        ljm.eWriteName(handle, "DAC0", v)
        print(f"  {v:.1f}V", end="\r")
        time.sleep(0.5)

    print("\nRamp complete")
    print_status()

    print("\n" + "=" * 50)
    print("ALL TESTS COMPLETE")
    print("=" * 50)

except KeyboardInterrupt:
    print("\n\n** INTERRUPTED BY USER **")

except Exception as e:
    print(f"\n** ERROR: {e} **")

finally:
    safe_shutdown()
