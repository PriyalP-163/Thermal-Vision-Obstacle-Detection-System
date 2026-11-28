import cv2
import numpy as np
from ultralytics import YOLO
import winsound
import time

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None

# ================= ARDUINO SERIAL CONFIGURATION =================
def detect_arduino_port():
    """Auto-detects Arduino / USB-Serial COM port."""
    if serial is not None:
        for p in serial.tools.list_ports.comports():
            desc = p.description.lower()
            if "arduino" in desc or "usb serial" in desc or "ch340" in desc or "ftdi" in desc:
                return p.device
    return "COM5"  # Fallback default port

ARDUINO_PORT = detect_arduino_port()
BAUD_RATE = 9600
arduino = None
last_arduino_state = None

def init_arduino(port=ARDUINO_PORT, baudrate=BAUD_RATE):
    """Initializes Serial connection to Arduino Uno."""
    global arduino
    if serial is None:
        print("[WARNING] 'pyserial' not installed. Run: pip install pyserial")
        return None

    if arduino is not None and getattr(arduino, "is_open", False):
        return arduino

    try:
        arduino = serial.Serial(port, baudrate, timeout=0.1)
        time.sleep(2)  # Allow Arduino time to reset on connection
        print(f"[INFO] Arduino connected successfully on {port}")
        send_arduino_signal('0')  # Default to Safe (Green LED ON)
    except Exception as e:
        print(f"[WARNING] Arduino not detected on {port}: {e}")
        print("[INFO] Detection will run in visual-only mode.")
        arduino = None
    return arduino

def send_arduino_signal(signal_char):
    """Sends '1' (Unsafe / Person detected) or '0' (Safe / No person) to Arduino."""
    global arduino, last_arduino_state
    if arduino is not None and getattr(arduino, "is_open", False):
        if signal_char != last_arduino_state:
            try:
                arduino.write(signal_char.encode())
                last_arduino_state = signal_char
            except Exception as e:
                print(f"[ERROR] Failed to send serial command: {e}")

# Load YOLO model
model = YOLO("yolov8n.pt")  

# Store previous object data
previous_objects = {}

def calculate_risk(area, prev_area, center, prev_center):
    risk = 0

    if prev_area is not None and area > prev_area:
        risk += 3

    if area > 20000:
        risk += 3

    if prev_center is not None:
        if abs(center - prev_center) < 20:
            risk += 2

    return risk


def process_frame(frame):
    global previous_objects

    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    thermal = cv2.applyColorMap(gray, cv2.COLORMAP_JET)

    results = model.track(thermal, persist=True)

    current_objects = {}
    nearest_object = None
    max_area = 0
    max_risk = 0
    person_detected = False

    for r in results:
        if r.boxes is None:
            continue

        for box in r.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            cls = int(box.cls[0])
            label = model.names[cls]

            # Simplify classes & check for person
            if label == "person":
                label = "human"
                person_detected = True
            elif label in ["dog", "cat", "cow", "horse", "tiger", "bear", "zebra", "giraffe"]:
                label = "animal"
            else:
                label = "obstacle"

            track_id = int(box.id[0]) if box.id is not None else None

            area = (x2 - x1) * (y2 - y1)
            center = (x1 + x2) // 2
            frame_width = thermal.shape[1]

            direction = "CENTER"
            if center < frame_width * 0.33:
                direction = "LEFT"
            elif center > frame_width * 0.66:
                direction = "RIGHT"

            prev_area = None
            prev_center = None

            if track_id in previous_objects:
                prev_area = previous_objects[track_id]["area"]
                prev_center = previous_objects[track_id]["center"]

            risk = calculate_risk(area, prev_area, center, prev_center)

            max_risk = max(max_risk, risk)

            # Alert levels
            if risk > 6:
                alert = "HIGH"
                color = (0, 0, 255)
                winsound.Beep(1000, 200)
            elif risk > 3:
                alert = "MEDIUM"
                color = (0, 255, 255)
                winsound.Beep(500, 100)
            else:
                alert = "LOW"
                color = (0, 255, 0)

            # Nearest object
            if area > max_area:
                max_area = area
                nearest_object = label

            # Draw box
            cv2.rectangle(thermal, (x1, y1), (x2, y2), color, 2)
            cv2.putText(thermal, f"{label} | {alert} | {direction}",
                        (x1, y1 - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)

            if track_id is not None:
                current_objects[track_id] = {
                    "area": area,
                    "center": center
                }

    previous_objects = current_objects

    # Arduino Zone Signal (Safe = Green LED, Unsafe = Red LED)
    if max_risk > 6:
        send_arduino_signal('1')  # Unsafe: high risk -> Red LED ON
        zone_text = "ZONE: UNSAFE (High Risk)"
        zone_color = (0, 0, 255)  # Red
    else:
        send_arduino_signal('0')  # Safe: No person -> Green LED ON
        zone_text = "ZONE: SAFE (Low Risk)"
        zone_color = (0, 255, 0)  # Green

    cv2.putText(thermal, zone_text,
                (20, thermal.shape[0] - 20),
                cv2.FONT_HERSHEY_SIMPLEX, 0.75, zone_color, 2)

    # Global warning
    warning_text = ""
    if max_risk > 6:
        warning_text = "DANGER! MOVE BACK"
    elif max_risk > 3:
        warning_text = "BE CAREFUL"

    if warning_text:
        cv2.putText(thermal, warning_text,
                    (50, 80),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    1, (0, 0, 255), 3)

    # Show nearest object
    if nearest_object:
        cv2.putText(thermal, f"Nearest: {nearest_object}",
                    (20, 40),
                    cv2.FONT_HERSHEY_SIMPLEX, 1,
                    (255, 255, 255), 2)

    return thermal


# ================= CAMERA =================
def run_camera():
    init_arduino()
    cap = cv2.VideoCapture(0)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        output = process_frame(frame)
        cv2.imshow("Camera Detection", output)

        if cv2.waitKey(1) & 0xFF == 27:
            break

    cap.release()
    cv2.destroyAllWindows()
    send_arduino_signal('0')


# ================= IMAGE =================
def run_image(path):
    init_arduino()
    img = cv2.imread(path)

    output = process_frame(img)

    cv2.imshow("Image Detection", output)
    cv2.waitKey(0)
    cv2.destroyAllWindows()
    send_arduino_signal('0')


# ================= VIDEO =================
def run_video(path):
    init_arduino()
    cap = cv2.VideoCapture(path)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        output = process_frame(frame)
        cv2.imshow("Video Detection", output)

        if cv2.waitKey(1) & 0xFF == 27:
            break

    cap.release()
    cv2.destroyAllWindows()
    send_arduino_signal('0')