"""
AI Rock Paper Scissors - Flask backend (OPTIMIZED for speed)
"""

import json
import os
import random
import sys
import threading
import time
import urllib.request

import cv2
import mediapipe as mp
from flask import Flask, Response, jsonify, render_template
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

# ---------------------------------------------------------------------------
# Configuration (OPTIMIZED)
# ---------------------------------------------------------------------------

CAMERA_INDEX = 0  # 0 = built-in, 1 = DroidCam
FRAME_WIDTH = 320  # ✅ Reduced for speed
FRAME_HEIGHT = 240  # ✅ Reduced for speed
JPEG_QUALITY = 60  # ✅ Lower quality = faster
SMOOTHING = 3  # ✅ Reduced for faster response

# Model - use lite for speed
MODEL_FILENAME = "hand_landmarker.task"
MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker_lite/float16/1/hand_landmarker_lite.task"

# ---------------------------------------------------------------------------
# Game rules
# ---------------------------------------------------------------------------

MOVES = ["rock", "paper", "scissors"]
WIN_PAIRS = {("rock", "scissors"), ("scissors", "paper"), ("paper", "rock")}

def decide(user, ai):
    if user == ai:
        return "draw"
    return "win" if (user, ai) in WIN_PAIRS else "lose"

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = Flask(__name__)
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(HERE, MODEL_FILENAME)

# ---------------------------------------------------------------------------
# Download Model if missing
# ---------------------------------------------------------------------------

def ensure_model():
    if os.path.exists(MODEL_PATH):
        return
    print("[AI RPS] Downloading model...")
    try:
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)
        print("[AI RPS] Model downloaded!")
    except Exception as e:
        print(f"[AI RPS] ERROR: {e}")

# ---------------------------------------------------------------------------
# Build Detector
# ---------------------------------------------------------------------------

def build_detector():
    base_options = mp_python.BaseOptions(model_asset_path=MODEL_PATH)
    options = mp_vision.HandLandmarkerOptions(
        base_options=base_options,
        running_mode=mp_vision.RunningMode.VIDEO,
        num_hands=1,
        min_hand_detection_confidence=0.3,  # ✅ Lower for speed
        min_hand_presence_confidence=0.3,   # ✅ Lower for speed
        min_tracking_confidence=0.3         # ✅ Lower for speed
    )
    return mp_vision.HandLandmarker.create_from_options(options)

# ---------------------------------------------------------------------------
# Gesture Classification
# ---------------------------------------------------------------------------

def classify(landmarks):
    index_up = landmarks[8].y < landmarks[6].y
    middle_up = landmarks[12].y < landmarks[10].y
    ring_up = landmarks[16].y < landmarks[14].y
    pinky_up = landmarks[20].y < landmarks[18].y
    
    fingers_up = sum([index_up, middle_up, ring_up, pinky_up])
    
    if fingers_up == 0:
        return "rock"
    elif fingers_up == 4:
        return "paper"
    elif fingers_up == 2 and index_up and middle_up and not ring_up and not pinky_up:
        return "scissors"
    else:
        return "invalid"

# ---------------------------------------------------------------------------
# Draw Hand Skeleton (SIMPLIFIED for speed)
# ---------------------------------------------------------------------------

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (0, 9), (9, 10), (10, 11), (11, 12),
    (0, 13), (13, 14), (14, 15), (15, 16),
    (0, 17), (17, 18), (18, 19), (19, 20),
    (5, 9), (9, 13), (13, 17)
]

def draw_skeleton(frame, landmarks, w, h):
    for connection in HAND_CONNECTIONS:
        start = landmarks[connection[0]]
        end = landmarks[connection[1]]
        x1, y1 = int(start.x * w), int(start.y * h)
        x2, y2 = int(end.x * w), int(end.y * h)
        cv2.line(frame, (x1, y1), (x2, y2), (96, 242, 0), 1)  # ✅ Thinner line

    for lm in landmarks:
        x, y = int(lm.x * w), int(lm.y * h)
        cv2.circle(frame, (x, y), 2, (96, 242, 0), -1)  # ✅ Smaller dots

# ---------------------------------------------------------------------------
# Game State
# ---------------------------------------------------------------------------

class GameState:
    def __init__(self):
        self._lock = threading.Lock()
        self._jpeg = None
        self.gesture = "none"
        self.wins = 0
        self.losses = 0
        self.draws = 0
        self.round = None
        self.round_id = 0

    def update_frame(self, jpeg, gesture):
        with self._lock:
            self._jpeg = jpeg
            self.gesture = gesture

    def read_jpeg(self):
        with self._lock:
            return self._jpeg

    def snapshot(self):
        with self._lock:
            return {
                "gesture": self.gesture,
                "wins": self.wins,
                "losses": self.losses,
                "draws": self.draws,
                "round": self.round,
                "roundId": self.round_id,
            }

    def play(self):
        with self._lock:
            user = self.gesture
        print(f"[DEBUG] Playing with gesture: {user}")
        
        if user not in MOVES:
            return {
                "resolved": False, 
                "reason": "no_gesture",
                "wins": self.wins,
                "losses": self.losses,
                "draws": self.draws,
                "round": None
            }

        ai = random.choice(MOVES)
        result = decide(user, ai)

        with self._lock:
            if result == "win":
                self.wins += 1
            elif result == "lose":
                self.losses += 1
            else:
                self.draws += 1
            self.round_id += 1
            self.round = {
                "id": self.round_id,
                "userMove": user,
                "aiMove": ai,
                "result": result,
                "wins": self.wins,
                "losses": self.losses,
                "draws": self.draws,
            }
            
        return {
            "resolved": True,
            "round": self.round,
            "wins": self.wins,
            "losses": self.losses,
            "draws": self.draws,
        }

    def reset(self):
        with self._lock:
            self.wins = 0
            self.losses = 0
            self.draws = 0
            self.round = None
            self.round_id = 0
        return self.snapshot()

game = GameState()

# ---------------------------------------------------------------------------
# Camera Worker (OPTIMIZED)
# ---------------------------------------------------------------------------

def open_camera():
    backend = cv2.CAP_DSHOW if sys.platform.startswith("win") else cv2.CAP_ANY
    cap = cv2.VideoCapture(CAMERA_INDEX, backend)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    return cap

def camera_worker():
    ensure_model()
    try:
        detector = build_detector()
    except Exception as e:
        print(f"[AI RPS] ERROR: {e}")
        return

    cap = open_camera()
    if not cap.isOpened():
        print(f"[AI RPS] Camera {CAMERA_INDEX} not found!")
        return

    print(f"[AI RPS] Camera {CAMERA_INDEX} ready!")
    encode_params = [int(cv2.IMWRITE_JPEG_QUALITY), JPEG_QUALITY]
    history = []
    start_time = time.monotonic()
    last_ts = -1
    
    # ✅ Frame skipping: process every 2nd frame
    frame_counter = 0

    while True:
        ok, frame = cap.read()
        if not ok:
            time.sleep(0.01)
            continue
        
        frame_counter += 1
        
        # ✅ Skip every 2nd frame for speed
        if frame_counter % 2 == 0:
            # Still need to keep the stream alive with the last frame
            jpeg = game.read_jpeg()
            if jpeg:
                # Just keep streaming the last frame
                pass
            time.sleep(0.02)
            continue

        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)

        ts = int((time.monotonic() - start_time) * 1000)
        if ts <= last_ts:
            ts = last_ts + 1
        last_ts = ts

        result = detector.detect_for_video(mp_image, ts)

        raw = "none"
        if result.hand_landmarks:
            landmarks = result.hand_landmarks[0]
            raw = classify(landmarks)
            draw_skeleton(frame, landmarks, w, h)

        history.append(raw)
        if len(history) > SMOOTHING:
            history.pop(0)

        gesture = "none"
        if history:
            gesture = max(set(history), key=history.count)

        ok, buffer = cv2.imencode(".jpg", frame, encode_params)
        if ok:
            game.update_frame(buffer.tobytes(), gesture)

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

def mjpeg_generator():
    boundary = b"--frame\r\n"
    while True:
        jpeg = game.read_jpeg()
        if jpeg is None:
            time.sleep(0.03)
            continue
        yield boundary + b"Content-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
        time.sleep(0.03)

def game_event_stream():
    while True:
        snapshot = game.snapshot()
        yield f"data: {json.dumps(snapshot)}\n\n"
        time.sleep(0.05)

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/video_feed")
def video_feed():
    return Response(mjpeg_generator(), mimetype="multipart/x-mixed-replace; boundary=frame")

@app.route("/game")
def game_feed():
    return Response(
        game_event_stream(),
        mimetype="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )

@app.route("/play", methods=["POST"])
def play():
    result = game.play()
    return jsonify(result)

@app.route("/reset", methods=["POST"])
def reset():
    return jsonify(game.reset())

# ---------------------------------------------------------------------------
# Run Server
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    worker = threading.Thread(target=camera_worker, daemon=True)
    worker.start()

    print("\n" + "=" * 50)
    print("✊✋✌️ AI ROCK PAPER SCISSORS (OPTIMIZED)")
    print("=" * 50)
    print("\n🚀 Starting server...")
    print("🌐 Open your browser and go to: http://127.0.0.1:5000")
    print("📌 Press Ctrl+C to stop\n")
    print("=" * 50 + "\n")

    app.run(host="0.0.0.0", port=5000, threaded=True, debug=False, use_reloader=False)