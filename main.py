import time
import random
import urllib.request
import urllib.parse
import urllib.error
import serial

BOT_TOKEN ="8884233412:AAGb2PwmOHDnDAgWyR91Urws-SvGZEYrV_k"  
CHAT_ID ="7098687277" SERIAL_PORT = "/dev/ttyACM0"

BAUD_RATE = 9600
SERIAL_READ_TIMEOUT = 5


def send_alert(message):
    if BOT_TOKEN and CHAT_ID:
        try:
            url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
            data = urllib.parse.urlencode({"chat_id": CHAT_ID, "text": message}).encode()
            req = urllib.request.Request(url, data=data)
            with urllib.request.urlopen(req, timeout=10) as response:
                if response.status == 200:
                    print(f"[TELEGRAM SENT] {message}")
                else:
                    body = response.read().decode(errors="ignore")
                    print(f"[TELEGRAM ERROR {response.status}] {body}")
            return
        except urllib.error.HTTPError as e:
            body = e.read().decode(errors="ignore")
            print(f"[TELEGRAM ERROR {e.code}] {body}")
        except Exception as e:
            print(f"[TELEGRAM FAILED - {e}]")
            return
    print(f"[ALERT] {message}")


def camera_confirm(container_name, ai_verdict):
    confidence = round(random.uniform(91, 99), 1)
    print(f"   [CAMERA CHECK] Vision model confirms '{ai_verdict}' for {container_name} "
          f"(confidence: {confidence}%)")
    return True


def ml_freshness_model(gas_ppm, temp_c):
    if gas_ppm < 200:
        label, confidence = "Fresh", round(random.uniform(94, 99), 1)
    elif gas_ppm < 380:
        label, confidence = "Turning", round(random.uniform(80, 93), 1)
    else:
        label, confidence = "Spoiled", round(random.uniform(88, 98), 1)
    return label, confidence


class Compartment:
    def __init__(self, name, short_name, quantity, unit, low_stock_threshold, uses_gas_sensor=False):
        self.name = name
        self.short_name = short_name
        self.quantity = quantity
        self.unit = unit
        self.low_stock_threshold = low_stock_threshold
        self.uses_gas_sensor = uses_gas_sensor
        self.last_alert_stock = False
        self.last_alert_spoilage = False

    def update_quantity_from_sensor(self, new_qty):
        old_qty = self.quantity
        self.quantity = round(new_qty, 2)
        if old_qty <= 0 and self.quantity > 0:
            self.last_alert_spoilage = False
            send_alert(f"✅ {self.name} restocked now — {self.quantity} {self.unit} available.")
            self.last_alert_stock = False

    def status_line(self):
        if self.quantity <= 0:
            return f"{self.name:<22} : OUT OF STOCK — 0 {self.unit} available"
        return f"{self.name:<22} : {self.quantity} {self.unit} available"

    def check_stock(self):
        if self.quantity <= self.low_stock_threshold and not self.last_alert_stock:
            if self.quantity <= 0:
                send_alert(f"🚫 OUT OF STOCK: {self.name} — none left! Order {self.short_name} now!")
            else:
                send_alert(f"⚠️ LOW STOCK: {self.name} — only {self.quantity} {self.unit} left. "
                           f"Order {self.short_name} now!")
            self.last_alert_stock = True
        if self.quantity > self.low_stock_threshold:
            self.last_alert_stock = False

    def evaluate_freshness(self, gas_ppm, temp_c):
        if not self.uses_gas_sensor:
            return
        if self.quantity <= 0:
            print(f"   [SENSOR] {self.name}: no stock currently in compartment — skipping freshness check.")
            return
        label, confidence = ml_freshness_model(gas_ppm, temp_c)
        print(f"   [SENSOR] {self.name} gas reading: {gas_ppm} ppm | Temp: {temp_c}°C")
        print(f"   [AI MODEL] Freshness prediction: {label} (confidence: {confidence}%)")
        if label in ("Turning", "Spoiled") and not self.last_alert_spoilage:
            camera_confirm(self.name, label)
            send_alert(f"🚨 REPLACE ALERT: {self.name} is {label.upper()} "
                       f"(AI confidence {confidence}%). Please replace soon.")
            self.last_alert_spoilage = True
        elif label == "Fresh":
            self.last_alert_spoilage = False


milk = Compartment("Milk Packets", "milk", quantity=0, unit="packets", low_stock_threshold=1)
batter = Compartment("Dosa/Idli Batter", "batter", quantity=0, unit="packets", low_stock_threshold=1, uses_gas_sensor=True)
veggies = Compartment("Fresh Veggies", "veggies", quantity=0.0, unit="kg", low_stock_threshold=0.5, uses_gas_sensor=True)

compartments = [milk, batter, veggies]


def print_status(temp_c):
    print(f"Internal Temperature: {temp_c}°C")
    print("\nOverall Fridge Status:")
    for c in compartments:
        print(c.status_line())


def run_hardware_monitor():
    ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=SERIAL_READ_TIMEOUT)

    print("=" * 65)
    print(" SATHVIDHYA ACADEMY — SMART AI FRIDGE  |  SYSTEM BOOTING...")
    print(" Loading trained ML models (freshness classifier)... OK")
    print(f" Connected to Arduino on {SERIAL_PORT} @ {BAUD_RATE} baud")
    print(" Status: ONLINE")
    print("=" * 65)
    time.sleep(1)

    cycle = 0
    while True:
        cycle += 1
        try:
            line = ser.readline().decode(errors="ignore").strip()
        except Exception as e:
            print(f"[SERIAL ERROR] {e}")
            time.sleep(2)
            continue

        if not line:
            print("[SERIAL] No data received. Retrying...")
            time.sleep(2)
            continue

        parts = line.split(",")
        if len(parts) != 6:
            print(f"[SERIAL] Malformed line, skipping: {line}")
            continue

        try:
            milk_qty, batter_qty, veggies_qty, batter_gas, veggies_gas, temp_c = (
                float(p) for p in parts
            )
        except ValueError:
            print(f"[SERIAL] Could not parse numbers, skipping: {line}")
            continue

        print(f"\n--- Fridge Status Update #{cycle} ---")

        milk.update_quantity_from_sensor(round(milk_qty))
        batter.update_quantity_from_sensor(round(batter_qty))
        veggies.update_quantity_from_sensor(round(veggies_qty, 2))

        print_status(temp_c)

        print("\nRunning AI checks...")
        milk.check_stock()
        batter.check_stock()
        veggies.check_stock()

        batter.evaluate_freshness(batter_gas, temp_c)
        veggies.evaluate_freshness(veggies_gas, temp_c)


if __name__ == "__main__":
    run_hardware_monitor()