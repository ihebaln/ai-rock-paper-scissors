# ✊✋✌️ AI Rock Paper Scissors

Play Rock Paper Scissors against AI using your hand gestures! Real-time hand tracking with MediaPipe. 🎮🤖

## ✨ Features

- ✊ **Real-time Gesture Detection** - Rock, Paper, Scissors with your hand
- 🤖 **AI Opponent** - Random AI moves with instant results
- 🎯 **Live Camera Feed** - See yourself playing in real-time
- 📊 **Score Tracking** - Wins, Losses, Draws
- 🎨 **Modern UI** - Glassmorphism design with neon accents
- 🚀 **Optimized Performance** - Fast and smooth gameplay
- 🏷️ **Branding** - "by y3shiri"

## 🎮 How to Play

| Gesture | Hand Sign | What AI Sees |
|---------|-----------|--------------|
| ✊ **Rock** | Closed fist | 0 fingers up |
| ✋ **Paper** | Open hand | 4 fingers up |
| ✌️ **Scissors** | Two fingers up | Index + Middle fingers up |

### Game Flow

1. Show your hand to the camera
2. Make a gesture (Rock, Paper, or Scissors)
3. Click **"Play"** or turn on **"Auto"** mode
4. Watch the countdown (3, 2, 1, GO!)
5. AI detects your gesture and chooses its move
6. Result is displayed instantly (Win / Lose / Draw)
7. Score updates automatically

## 🛠️ Technologies

- **Python 3.9+** - Backend
- **Flask** - Web server
- **MediaPipe** - Hand tracking AI
- **OpenCV** - Video processing
- **HTML/CSS/JS** - Frontend UI

## 📦 Installation

### 1. Clone or Download


git clone https://github.com/ihebaln/ai-rock-paper-scissors.git
cd ai-rock-paper-scissors

2. Install Dependencies

pip install -r requirements.txt
3. Download AI Model
Download hand_landmarker.task from:
https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker_lite/float16/1/hand_landmarker_lite.task
Place it in the same folder as app.py

5. Run the App
python app.py

6. Open Browser
http://localhost:5000