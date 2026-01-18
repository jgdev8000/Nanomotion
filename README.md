# Nanomotion AB5 Controller

Control software for Nanomotion AB5 piezoelectric motor driver using LabJack T7-Pro.

## Hardware

- **Motor Driver:** Nanomotion AB5 (±10V analog velocity command)
- **DAQ:** LabJack T7-Pro
- **Relay Module:** 5V relay (ACTIVE-HIGH) for motor enable
- **DAC:** LJTick-DAC for ±10V output

## Wiring

| LabJack T7-Pro | AB5 Pin | Description |
|----------------|---------|-------------|
| TDAC OUT | Pin 1 | Velocity command (±10V) |
| GND | Pin 2/14 | Ground |
| FIO4 → Relay NO | Pin 24 | Enable (short to GND to enable) |

| Relay Module | Connection |
|--------------|------------|
| VCC | T7 VS (5V) |
| GND | T7 GND |
| IN | T7 FIO4 |
| COM | AB5 Pin 24 |
| NO | AB5 Pin 2 (GND) |

## Files

| File | Description |
|------|-------------|
| `lj4.py` | Main controller class and test |
| `test1.py` | Comprehensive test program |
| `safe_test.py` | Interactive test with Ctrl+C stop |
| `set_offset.py` | AB5 Set_Offset calibration procedure |
| `relay-test.py` | Relay toggle test |
| `diag.py` | Basic I/O diagnostics |

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install labjack-ljm
```

## AB5 Set_Offset Calibration

1. Enable motor, find standstill voltage
2. Disable → Enable toggle while holding voltage
3. Short Pin 19 to GND for ~1 second
4. Release

```bash
python set_offset.py
```

## Usage

```python
from lj4 import SingleAxisAB5Controller

controller = SingleAxisAB5Controller()
controller.enable()
controller.set_velocity(1.0)  # ±10V range
controller.set_velocity(0.0)
controller.disable()
controller.safe_shutdown()
```

## Safety

- Always have Ctrl+C ready to abort
- Motor enable requires relay energized (FIO4=HIGH)
- DAC0=0V should equal zero velocity after calibration
