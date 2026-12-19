import machine
import onewire
import ds18x20
import time
import math

# ==========================================
# 1. INITIALIZE ALL THREE SENSORS
# ==========================================
# DS18B20 Temperature Probe on D4 (GPIO 4)
ds_pin = machine.Pin(4)
ds = ds18x20.DS18X20(onewire.OneWire(ds_pin))
roms = ds.scan()

# MPU6050 Accelerometer on SCL=D22 (GPIO 22), SDA=D21 (GPIO 21)
i2c = machine.I2C(0, scl=machine.Pin(22), sda=machine.Pin(21), freq=400000)
MPU_ADDR = 0x68
mpu_ok = False
try:
    i2c.writeto_mem(MPU_ADDR, 0x6B, b'\x00')  # Wake up MPU6050 from sleep mode
    mpu_ok = True
except Exception:
    pass

# NEO-6M GPS on RX2=GPIO 16, TX2=GPIO 17 (9600 baud)
uart_gps = machine.UART(2, baudrate=9600, tx=17, rx=16)

print("==================================================")
print("SMART CATTLE COLLAR - ALL-IN-ONE SENSOR TEST")
print(f"DS18B20 Detected : {len(roms) > 0} (Count: {len(roms)})")
print(f"MPU6050 Detected : {mpu_ok}")
print("GPS UART Initialized on RX2(16)/TX2(17)")
print("==================================================\n")

prev_mag = 1.0
activity_index = 0

def parse_gps(raw_bytes):
    """Extracts latitude & longitude if GPS has a satellite lock ('A'), else reports status."""
    try:
        text = raw_bytes.decode('utf-8', 'ignore')
        for line in text.split('\n'):
            if '$GPRMC' in line or '$GNRMC' in line:
                parts = line.split(',')
                if len(parts) > 6:
                    if parts[2] == 'A':  # 'A' = Active satellite fix
                        lat_raw = float(parts[3])
                        lat = int(lat_raw / 100) + (lat_raw - int(lat_raw / 100) * 100) / 60.0
                        if parts[4] == 'S':
                            lat = -lat
                        lon_raw = float(parts[5])
                        lon = int(lon_raw / 100) + (lon_raw - int(lon_raw / 100) * 100) / 60.0
                        if parts[6] == 'W':
                            lon = -lon
                        return f"LOCKED ({lat:.5f}, {lon:.5f})"
                    else:
                        return "Connected (Searching for Satellites - take near window)"
        return "Connected (Receiving NMEA data...)"
    except Exception:
        return "Connected (Parsing frame...)"

# ==========================================
# 2. MAIN LOOP (RUNS ONCE EVERY 1000 MS)
# ==========================================
cycle = 1
while True:
    loop_start = time.ticks_ms()

    # Step A: Start DS18B20 temperature conversion (needs 750 ms to finish)
    if roms:
        try:
            ds.convert_temp()
        except Exception:
            pass

    # Step B: Read MPU6050 Accelerometer (X, Y, Z)
    if mpu_ok:
        try:
            data = i2c.readfrom_mem(MPU_ADDR, 0x3B, 6)
            ax = int.from_bytes(data[0:2], 'big')
            ay = int.from_bytes(data[2:4], 'big')
            az = int.from_bytes(data[4:6], 'big')
            if ax >= 32768: ax -= 65536
            if ay >= 32768: ay -= 65536
            if az >= 32768: az -= 65536

            # Convert raw values to G-force & calculate motion delta
            gx, gy, gz = ax / 16384.0, ay / 16384.0, az / 16384.0
            mag = math.sqrt(gx*gx + gy*gy + gz*gz)
            delta = abs(mag - prev_mag)
            prev_mag = mag
            activity_index = min(100, max(0, int(activity_index * 0.6 + delta * 120)))
            mpu_str = f"Motion: {activity_index}% (G: {mag:.2f}g)"
        except Exception as e:
            mpu_str = f"Read Error ({e})"
    else:
        mpu_str = "NOT DETECTED (Check D21/D22 & solder pins)"

    # Step C: Read NEO-6M GPS UART Buffer
    if uart_gps.any():
        gps_str = parse_gps(uart_gps.read())
    else:
        gps_str = "NO DATA (Check TX->RX2/16, RX->TX2/17)"

    # Step D: Wait until 750 ms has passed since Step A, then read DS18B20
    elapsed = time.ticks_diff(time.ticks_ms(), loop_start)
    if elapsed < 750:
        time.sleep_ms(750 - elapsed)

    if roms:
        try:
            temp_c = round(ds.read_temp(roms[0]), 2)
            status = "FEVER ALERT!" if temp_c >= 32.5 else "Normal"
            temp_str = f"{temp_c} °C [{status}]"
        except Exception as e:
            temp_str = f"Read Error ({e})"
    else:
        temp_str = "NOT DETECTED (Check D4 & 4.7k resistor)"

    # Step E: Print Unified 1-Second Report
    print(f"[{cycle:03d}] TEMP: {temp_str}  |  MPU: {mpu_str}  |  GPS: {gps_str}")
    cycle += 1

    # Step F: Pad remaining time so total loop = exact 100 ms
    total_elapsed = time.ticks_diff(time.ticks_ms(), loop_start)
    if total_elapsed < 100:
        time.sleep_ms(100 - total_elapsed)
