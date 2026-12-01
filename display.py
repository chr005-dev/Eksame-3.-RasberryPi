from luma.core.interface.serial import i2c
from luma.oled.device import ssd1309
from luma.core.render import canvas
from PIL import ImageFont


class ParkingDisplay:
    def __init__(self):
        interface = i2c(port=1, address=0x3C)

        self.device = ssd1309(
            interface,
            width=128,
            height=64
        )

        self.font = ImageFont.load_default()

        self.large_font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            14
        )

    def update(self, distance, status, api_status="--"):
        with canvas(self.device) as draw:

            # Header
            draw.text(
                (3, 0), "SMARTPARKING",
                font=self.font, fill="white"
            )

            draw.text(
                (103, 0), "P-01",
                font=self.font, fill="white"
            )

            draw.line((0, 12, 127, 12), fill="white")

            # Parking space
            draw.rectangle(
                (3, 16, 33, 46),
                outline="white"
            )

            if status == "Optaget":
                draw.rounded_rectangle(
                    (11, 18, 25, 44),
                    radius=4, fill="white"
                )

                draw.rectangle(
                    (13, 23, 23, 28),
                    fill="black"
                )

                draw.rectangle(
                    (13, 35, 23, 40),
                    fill="black"
                )
            else:
                symbol = "P" if status == "Ledig" else "?"

                draw.text(
                    (13, 22), symbol,
                    font=self.large_font,
                    fill="white"
                )

            # Parking status
            draw.text(
                (40, 15), "STATUS",
                font=self.font, fill="white"
            )

            draw.text(
                (39, 25), status.upper(),
                font=self.large_font,
                fill="white"
            )

            # Distance
            distance_text = (
                "--" if distance is None
                else f"{distance:.1f}"
            )

            draw.text(
                (39, 41), f"Afst: {distance_text} cm",
                font=self.font, fill="white"
            )

            # Footer
            draw.line((0, 52, 127, 52), fill="white")

            sensor_status = (
                "FEJL" if distance is None else "OK"
            )

            draw.text(
                (3, 54), f"Sensor: {sensor_status}",
                font=self.font, fill="white"
            )

            draw.text(
                (73, 54), f"API: {api_status}",
                font=self.font, fill="white"
            )

    def clear(self):
        self.device.clear()
