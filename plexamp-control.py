import serial
import subprocess
import time
import glob
import xml.etree.ElementTree as ET
import random

# ----------------------------
# Config
# ----------------------------
BAUD_RATE = 115200
PLEXAMP_HOST = "http://127.0.0.1:32500"

COMMANDS = {
    "PLAY": f"curl -s {PLEXAMP_HOST}/player/playback/play",
    "PAUSE": f"curl -s {PLEXAMP_HOST}/player/playback/pause",
    "NEXT": f"curl -s {PLEXAMP_HOST}/player/playback/skipNext",
    "PREVIOUS": f"curl -s {PLEXAMP_HOST}/player/playback/skipPrevious",
}

VOLUME_STEP = 5       # How much to increase/decrease per press (0–100)
MIN_VOLUME = 0
MAX_VOLUME = 100
VOLUME_REFRESH_SEC = 30  # How often to refresh volume from Plexamp

# ----------------------------
# Globals
# ----------------------------
current_volume = None
last_volume_refresh = 0

# ----------------------------
# Helpers
# ----------------------------
def find_serial_device():
    """Return first /dev/ttyACM* device, or None if not found."""
    devices = glob.glob("/dev/ttyACM*")
    return devices[0] if devices else None


def run_command(cmd):
    """Run a shell command."""
    subprocess.run(cmd, shell=True)


def get_current_volume():
    """Fetch current volume level from Plexamp timeline XML."""
    try:
        comId = random.randint(1, 50000)
        result = subprocess.run(
            [
                "curl",
                "-s",
                f"{PLEXAMP_HOST}/player/timeline/poll?wait=1&includeMetadata=1&commandID={comId}&type=music",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        xml_data = result.stdout.strip()
        if not xml_data:
            return None

        root = ET.fromstring(xml_data)
        vol = root.find(".//Timeline")
        if vol is not None and "volume" in vol.attrib:
            return int(vol.attrib["volume"])
    except Exception as e:
        print(f"Failed to get current volume: {e}")
    return None


def set_volume(level):
    """Set the volume level on Plexamp."""
    global current_volume
    level = max(MIN_VOLUME, min(MAX_VOLUME, level))
    comId = random.randint(1, 50000)
    run_command(f'curl -s "{PLEXAMP_HOST}/player/playback/setParameters?volume={level}&commandID={comId}&type=music"')
    current_volume = level
    print(f"Set volume to {level}")


def change_volume(direction):
    """Increase or decrease volume."""
    global current_volume
    if current_volume is None:
        print("Volume unknown, fetching current...")
        current_volume = get_current_volume()
        if current_volume is None:
            print("Could not get current volume.")
            return

    if direction == "UP":
        new_level = current_volume + VOLUME_STEP
    else:
        new_level = current_volume - VOLUME_STEP

    set_volume(new_level)


# ----------------------------
# Main loop
# ----------------------------
def main():
    global current_volume, last_volume_refresh
    ser = None

    print("Fetching initial volume...")
    current_volume = get_current_volume()
    if current_volume is not None:
        print(f"Initial volume: {current_volume}")
    else:
        print("Warning: could not read initial volume.")

    while True:
        # Periodically refresh cached volume
        if time.time() - last_volume_refresh > VOLUME_REFRESH_SEC:
            new_vol = get_current_volume()
            if new_vol is not None and new_vol != current_volume:
                print(f"Volume updated externally: {new_vol}")
                current_volume = new_vol
            last_volume_refresh = time.time()

        # Ensure serial connection
        if ser is None or not ser.is_open:
            port = find_serial_device()
            if port:
                try:
                    ser = serial.Serial(port, BAUD_RATE, timeout=1)
                    print(f"Connected to {port}")
                except Exception as e:
                    print(f"Failed to open {port}: {e}")
                    ser = None
            else:
                print("No serial device found, retrying...")
                time.sleep(2)
                continue

        # Handle serial input
        try:
            line = ser.readline().decode("utf-8").strip()
            if not line:
                continue

            print(f"Received: {line}")

            if line in COMMANDS:
                run_command(COMMANDS[line])

            elif line == "VOL_UP":
                change_volume("UP")

            elif line == "VOL_DOWN":
                change_volume("DOWN")

        except serial.SerialException:
            print("Serial device disconnected")
            ser = None
            time.sleep(2)
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(1)


if __name__ == "__main__":
    main()


