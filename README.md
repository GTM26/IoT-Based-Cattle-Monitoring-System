# IoT-Based Cattle Monitoring System

An academic IoT prototype for cattle monitoring, combining temperature sensing, movement/activity estimation, and GPS-based location tracking.

## Hardware components

- ESP32 microcontroller
- DS18B20 temperature sensor
- MPU6050 accelerometer/gyroscope module
- NEO-6M GPS module

## MicroPython pin configuration

| Module | ESP32 connection |
|---|---|
| DS18B20 data | GPIO 4 |
| MPU6050 SDA | GPIO 21 |
| MPU6050 SCL | GPIO 22 |
| NEO-6M GPS RX (ESP32 receives) | GPIO 16 |
| NEO-6M GPS TX (ESP32 transmits) | GPIO 17 |

The GPS UART is configured for 9600 baud. The monitoring program reports temperature, a movement activity index, and GPS status/coordinates when a valid fix is available. Its configured temperature alert threshold is 32.5 °C.

## Project status and limitations

This is a college demonstration prototype, not a field-certified livestock health device. Sensor readings and alert thresholds require validation before any real-world animal monitoring use. GPS reception depends on satellite visibility and may take time to acquire a fix.

## Repository structure

- `MicroPython/` — ESP32 sensor monitoring code.
- `Hardware/` — hardware photographs and build references.
- `Documentation/` — project report and supporting material.
