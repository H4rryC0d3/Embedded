"""I2C helpers with clear errors when the bus is unavailable."""
import platform
import time
from config import I2C_BUS, DEVICE_ADDR, RETRY_COUNT, DELAY

bus = None
HARDWARE_ERROR = None
try:
    if platform.system() != "Linux":
        raise OSError("I2C bus access requires a Raspberry Pi running Linux.")
    import smbus
    bus = smbus.SMBus(I2C_BUS)
except (ImportError, OSError) as exc:
    HARDWARE_ERROR = str(exc)


def _unavailable():
    return f"I2C DEVICE NOT CONNECTED / UNAVAILABLE: {HARDWARE_ERROR}"


def safe_write(value):
    if HARDWARE_ERROR:
        return _unavailable()
    for _ in range(RETRY_COUNT):
        try:
            bus.write_byte(DEVICE_ADDR, value)
            return "Write Success"
        except OSError:
            time.sleep(DELAY)
    return "Write Failed (No ACK / Bus Issue)"


def safe_read():
    if HARDWARE_ERROR:
        return _unavailable()
    for _ in range(RETRY_COUNT):
        try:
            return f"Read Success: {bus.read_byte(DEVICE_ADDR)}"
        except OSError:
            time.sleep(DELAY)
    return "Read Failed"


def check_device():
    if HARDWARE_ERROR:
        return _unavailable()
    try:
        bus.write_byte(DEVICE_ADDR, 0)
        return "Device Found (ACK)"
    except OSError:
        return "Device NOT Found at configured address"


def scan_bus():
    if HARDWARE_ERROR:
        return [_unavailable()]
    found = []
    for addr in range(0x03, 0x78):
        try:
            bus.write_byte(addr, 0)
            found.append(hex(addr))
        except OSError:
            pass
    return found if found else ["No I2C devices found"]


def detect_data_corruption():
    if HARDWARE_ERROR:
        return _unavailable()
    try:
        first = bus.read_byte(DEVICE_ADDR)
        time.sleep(0.1)
        second = bus.read_byte(DEVICE_ADDR)
        return "Data OK" if first == second else "Data Corruption Detected"
    except OSError:
        return "Read failed: I2C device did not respond"


def check_bus():
    if HARDWARE_ERROR:
        return _unavailable()
    try:
        bus.read_byte(DEVICE_ADDR)
        return "Bus OK"
    except OSError:
        return "I2C device did not respond"
