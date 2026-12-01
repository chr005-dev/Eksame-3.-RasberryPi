import os
import json
from threading import Thread, Condition
from time import monotonic
from urllib.request import Request, build_opener, HTTPRedirectHandler
from urllib.error import HTTPError


API_URL = (
    "https://smartparking-eksamen-api-dsdyd8gffqc3bmdw"
    ".italynorth-01.azurewebsites.net/Parking/1/status"
)

HEARTBEAT_INTERVAL = 15
RETRY_INTERVAL = 3
REQUEST_TIMEOUT = 5


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class ParkingApiClient:
    def __init__(self):
        self._key = os.environ.get("SMARTPARKING_API_KEY")
        self._condition = Condition()
        self._occupied = None
        self._version = 0
        self._stopped = False
        self._status = "--" if self._key else "FEJL"
        self._opener = build_opener(NoRedirect())

        if self._key:
            self._thread = Thread(
                target=self._run,
                daemon=True
            )
            self._thread.start()
        else:
            print("API configuration missing")

    @property
    def status(self):
        with self._condition:
            return self._status

    def update(self, occupied):
        with self._condition:
            if occupied != self._occupied:
                self._occupied = occupied
                self._version += 1

                if occupied is None:
                    self._status = "--"
                else:
                    self._status = "VENT" if self._key else "FEJL"

                self._condition.notify_all()

    def _send(self, occupied):
        request = Request(
            API_URL,
            data=json.dumps(occupied).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "X-Api-Key": self._key
            },
            method="POST"
        )

        try:
            with self._opener.open(
                request, timeout=REQUEST_TIMEOUT
            ) as response:
                print(
                    f"API updated | HTTP {response.status} "
                    f"| Occupied: {occupied}"
                )
                return 200 <= response.status < 300

        except HTTPError as error:
            print(f"API error | HTTP {error.code}")
            return False

        except Exception as error:
            print(f"API unavailable | {type(error).__name__}")
            return False

    def _run(self):
        handled_version = -1
        next_attempt = 0

        while True:
            with self._condition:
                while True:
                    if self._stopped:
                        return

                    if self._occupied is None:
                        self._condition.wait()
                        continue

                    remaining = next_attempt - monotonic()

                    if self._version != handled_version or remaining <= 0:
                        occupied = self._occupied
                        version = self._version
                        break

                    self._condition.wait(timeout=remaining)

            success = self._send(occupied)

            with self._condition:
                handled_version = version

                if self._version == version:
                    self._status = "OK" if success else "FEJL"

                next_attempt = monotonic() + (
                    HEARTBEAT_INTERVAL if success
                    else RETRY_INTERVAL
                )

    def close(self):
        with self._condition:
            self._stopped = True
            self._condition.notify_all()
