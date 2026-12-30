import subprocess
import time
import signal
import sys
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parent
CHECK_TIMEOUT = 90

def run_parallel():
    # Start I2C (main.py) and UART (uart_test.py) in parallel.
    # Each script writes to its own log file; no shared logging.
    p1 = subprocess.Popen([sys.executable, str(ROOT / "main.py")], cwd=ROOT)
    time.sleep(1)  # small stagger so I2C starts first
    p2 = subprocess.Popen([sys.executable, str(ROOT / "uart_test.py")], cwd=ROOT)

    try:
        deadline = time.monotonic() + CHECK_TIMEOUT
        while True:
            p1_done = (p1.poll() is not None)
            p2_done = (p2.poll() is not None)

            if p1_done and p2_done:
                break

            if time.monotonic() >= deadline:
                print(f"HARDWARE CHECK TIMED OUT after {CHECK_TIMEOUT} seconds: no response from the I2C or UART device. Marking the connection check as timed out.", flush=True)
                for process in (p1, p2):
                    if process.poll() is None:
                        process.terminate()
                for process in (p1, p2):
                    try:
                        process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        process.kill()
                return (1, 1)

            time.sleep(0.5)

    except KeyboardInterrupt:
        print("\nStopping all tests (KeyboardInterrupt)...")
        for p in (p1, p2):
            try:
                p.send_signal(signal.SIGTERM)
            except Exception:
                pass
        raise

    print("=== ALL TESTS COMPLETED ===")
    # return exit codes for caller if needed
    return (p1.returncode, p2.returncode)

if __name__ == "__main__":
    codes = run_parallel()
    sys.exit(0 if all(code == 0 for code in codes) else 1)

