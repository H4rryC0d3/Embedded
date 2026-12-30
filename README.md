# I2C + UART Wirecheck

A local dashboard and real hardware test runner for I2C and UART. Missing hardware is reported as not connected; the project does not create simulated PASS results.

## Run the dashboard on Windows

Open PowerShell in this folder. Python 3.10 or newer is recommended.

```powershell
py -m pip install flask pyserial
py server.py
```

Open **http://127.0.0.1:8010**, then select **Run checks**. Windows cannot access the Raspberry Pi I2C bus, so I2C will report that the board or bus is unavailable. UART reports that the configured COM port is not connected if no matching port is present. These are real connection checks, not simulated results. Keep the terminal open while using the dashboard; press **Ctrl+C** to stop it.

Run the checks directly in PowerShell with:

```powershell
py parallel_runner.py
```

## Raspberry Pi hardware mode

Enable I2C and UART in `sudo raspi-config`, connect the devices, and install dependencies:

```bash
sudo apt update
sudo apt install python3-smbus i2c-tools
python3 -m pip install flask pyserial luma.oled pillow
i2cdetect -y 1
```

Set `DEVICE_ADDR` and `OLED_ADDR` in `config.py` to match your hardware. The default I2C device address is `0x3C`. To run hardware tests directly, use `python3 parallel_runner.py`. To launch the dashboard in hardware mode, run `I2C_UART_SIMULATION=0 python3 server.py`.

I2C wiring uses SDA GPIO2 (physical pin 3), SCL GPIO3 (pin 5), and GND. UART loopback uses TX GPIO14 (pin 8) connected to RX GPIO15 (pin 10), plus GND. Set `UART_PORT` to select a serial port (for example `/dev/ttyUSB0`).

## Notes

- The dashboard runs locally on `127.0.0.1:8010` and streams the test logs.
- Hardware test operations send bytes to the selected I2C device. Use a device that can safely accept them.
- Log files are written beside the scripts: `i2c_debug.log` and `uart_debug.log`.
