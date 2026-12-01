
import serial
from gpiozero import RGBLED
from time import sleep, monotonic
from display import ParkingDisplay
from api_client import ParkingApiClient

# Configuration
PARKING_THRESHOLD = 25
SENSOR_INTERVAL = 0.2
DISPLAY_RETRY_INTERVAL = 5
LOG_INTERVAL = 30

# Hardware initialization
led = RGBLED(red=22, green=27, blue=23)
sensor = serial.Serial("/dev/serial0", 9600, timeout=1)

display = None
next_display_retry = 0
last_display_data = None

last_status = None
last_log_time = 0

api = ParkingApiClient()


def get_distance():
    sensor.reset_input_buffer()
    sensor.write(b"\x55")

    data = sensor.read(2)

    if len(data) == 2:
        return int.from_bytes(data, "big") / 10

    return None


def is_occupied(distance):
    return distance < PARKING_THRESHOLD


def update_led(occupied):
    if occupied:
        led.color = (1, 0, 0)
    else:
        led.color = (0, 1, 0)


try:
    sleep(1)
    print("Smart Parking System started")

    while True:
        distance = get_distance()
        now = monotonic()

        # Determine parking status
        if distance is None:
            led.off()
            status = "Ukendt"
        else:
            occupied = is_occupied(distance)
            update_led(occupied)
            status = "Optaget" if occupied else "Ledig"

        api.update(None if distance is None else occupied)
        api_status = api.status

        # Reconnect the OLED display if unavailable
        if display is None and now >= next_display_retry:
            try:
                display = ParkingDisplay()
                last_display_data = None
                print("OLED display connected")

            except Exception as error:
                print(f"Display connection failed: {error}")
                next_display_retry = monotonic() + DISPLAY_RETRY_INTERVAL

        # Update the display when visible data changes
        display_data = (
            None if distance is None else f"{distance:.1f}",
            status,
            api_status
        )

        if display is not None and display_data != last_display_data:
            try:
                display.update(distance, status, api_status)
                last_display_data = display_data

            except Exception as error:
                print(f"Display error: {error}")
                display = None
                last_display_data = None
                next_display_retry = monotonic() + DISPLAY_RETRY_INTERVAL

        # Log status changes and periodic measurements
        if status != last_status or now - last_log_time >= LOG_INTERVAL:

            if distance is None:
                print("Sensor unavailable | Status: Ukendt")
            else:
                print(
                    f"Distance: {distance:.1f} cm "
                    f"| Status: {status}"
                )

            last_status = status
            last_log_time = now

        sleep(SENSOR_INTERVAL)

except KeyboardInterrupt:
    print("Smart Parking System stopped")

finally:
    api.close()
    led.off()
    led.close()
    sensor.close()

    if display is not None:
        try:
            display.clear()
        except Exception as error:
            print(f"Display cleanup failed: {error}")
