
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import webbrowser

HTML = r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>G0774 Airport Tug</title>
<style>
* { box-sizing: border-box; }

body {
    margin: 0;
    background: #101827;
    color: white;
    font-family: Arial, sans-serif;
    text-align: center;
}

h1 {
    margin: 12px 0 5px;
    color: #60a5fa;
}

p {
    margin: 5px;
    color: #cbd5e1;
}

canvas {
    display: block;
    margin: 12px auto;
    max-width: 96%;
    background: #64748b;
    border: 3px solid #94a3b8;
    border-radius: 10px;
}

button {
    padding: 10px 22px;
    margin: 5px;
    border: 0;
    border-radius: 7px;
    background: #2563eb;
    color: white;
    font-size: 15px;
    cursor: pointer;
}

button:hover {
    background: #1d4ed8;
}

#status {
    color: #facc15;
    font-weight: bold;
}

#menu {
    position: absolute;
    z-index: 5;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: min(440px, 90%);
    padding: 28px;
    background: rgba(15, 23, 42, 0.97);
    border: 2px solid #60a5fa;
    border-radius: 15px;
    box-shadow: 0 10px 35px rgba(0,0,0,0.5);
}

#menu h2 {
    color: #facc15;
    font-size: 28px;
}

#menu button {
    display: block;
    width: 85%;
    margin: 12px auto;
}

#instructions {
    display: none;
    position: absolute;
    z-index: 6;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: min(440px, 90%);
    padding: 25px;
    background: #1e293b;
    border: 2px solid #38bdf8;
    border-radius: 12px;
}

#instructions p {
    text-align: left;
    line-height: 1.7;
}

#instructions button {
    width: 80%;
}
</style>
</head>

<body>

<h1>G0774 Airport Tug</h1>
<p>Airport Aircraft Towing Simulation Game</p>
<p id="status">Welcome to G0774 Airport Tug</p>

<div id="menu">
    <h2>G0774 AIRPORT TUG</h2>
    <p>Welcome, Airport Tug Driver!</p>
    <p>Complete five levels by towing aircraft safely to parking zones.</p>

    <button onclick="startGame()">PLAY GAME</button>
    <button onclick="showInstructions()">INSTRUCTIONS</button>
    <button onclick="toggleSound()" id="soundButton">SOUND: ON</button>
</div>

<div id="instructions">
    <h2>HOW TO PLAY</h2>
    <p><b>W / Up Arrow:</b> Move forward</p>
    <p><b>S / Down Arrow:</b> Reverse</p>
    <p><b>A / Left Arrow:</b> Turn left</p>
    <p><b>D / Right Arrow:</b> Turn right</p>
    <p><b>H:</b> Activate or deactivate tow hook</p>
    <p><b>E:</b> Attach or detach aircraft</p>
    <p><b>Space:</b> Brake</p>
    <p>Take aircraft to the green parking zones. Avoid moving service vehicles!</p>
    <button onclick="hideInstructions()">BACK TO MENU</button>
</div>

<canvas id="game" width="960" height="540"></canvas>

<button onclick="startGame()">Start / Resume</button>
<button onclick="resetGame()">Restart Game</button>

<script>
const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");
const statusText = document.getElementById("status");
const menu = document.getElementById("menu");
const instructions = document.getElementById("instructions");
const soundButton = document.getElementById("soundButton");

const levelTargets = [1, 1, 2, 2, 3];
const levelTimes = [90, 100, 110, 120, 130];

let currentLevel = 1;
let parkedCount = 0;
let timeLeft = 90;

let gameStarted = false;
let gameOver = false;
let gameCompleted = false;
let lastTime = 0;

let collisionMessageTime = 0;
let collisionCooldown = 0;
let soundEnabled = true;

const keys = {};

let audioContext = null;
let engineOscillator = null;
let engineGain = null;

const tug = {
    x: 480,
    y: 390,
    angle: -Math.PI / 2,
    speed: 0,
    maxSpeed: 3.2
};

let hookEnabled = false;
let attachedPlane = null;

const aircraft = [];

const trafficVehicles = [
    { x: 300, y: 300, speed: 1.1, direction: 1, color: "#38bdf8" },
    { x: 700, y: 350, speed: 0.9, direction: -1, color: "#a3e635" },
    { x: 500, y: 245, speed: 0.7, direction: 1, color: "#c084fc" }
];

// Audio functions
function initializeAudio() {
    if (!soundEnabled || audioContext) return;

    const AudioContextClass =
        window.AudioContext || window.webkitAudioContext;

    if (!AudioContextClass) return;

    audioContext = new AudioContextClass();

    engineOscillator = audioContext.createOscillator();
    engineGain = audioContext.createGain();

    engineOscillator.type = "sawtooth";
    engineOscillator.frequency.value = 70;
    engineGain.gain.value = 0;

    engineOscillator.connect(engineGain);
    engineGain.connect(audioContext.destination);
    engineOscillator.start();
}

function playSound(frequency, duration, volume = 0.12) {
    if (!soundEnabled) return;

    initializeAudio();
    if (!audioContext) return;

    if (audioContext.state === "suspended") {
        audioContext.resume();
    }

    const oscillator = audioContext.createOscillator();
    const gain = audioContext.createGain();

    oscillator.type = "sine";
    oscillator.frequency.value = frequency;

    gain.gain.setValueAtTime(volume, audioContext.currentTime);
    gain.gain.exponentialRampToValueAtTime(
        0.001,
        audioContext.currentTime + duration
    );

    oscillator.connect(gain);
    gain.connect(audioContext.destination);

    oscillator.start();
    oscillator.stop(audioContext.currentTime + duration);
}

function updateEngineSound() {
    if (!soundEnabled || !audioContext || !engineGain || !engineOscillator) {
        return;
    }

    const volume = Math.min(Math.abs(tug.speed) / 25, 0.08);

    engineGain.gain.setTargetAtTime(
        gameStarted ? volume : 0,
        audioContext.currentTime,
        0.1
    );

    engineOscillator.frequency.setTargetAtTime(
        65 + Math.abs(tug.speed) * 35,
        audioContext.currentTime,
        0.1
    );
}

function toggleSound() {
    soundEnabled = !soundEnabled;
    soundButton.textContent = soundEnabled ? "SOUND: ON" : "SOUND: OFF";

    if (soundEnabled) {
        initializeAudio();
        playSound(650, 0.15);
    } else if (engineGain && audioContext) {
        engineGain.gain.setTargetAtTime(
            0,
            audioContext.currentTime,
            0.05
        );
    }
}

// Menu functions
function showInstructions() {
    menu.style.display = "none";
    instructions.style.display = "block";
}

function hideInstructions() {
    instructions.style.display = "none";
    menu.style.display = "block";
}

function startGame() {
    initializeAudio();

    if (gameOver || gameCompleted) {
        resetGame();
    }

    menu.style.display = "none";
    instructions.style.display = "none";

    gameStarted = true;
    statusText.textContent = "Level " + currentLevel + " - Game Running";

    playSound(700, 0.2);
}

function createAircraft() {
    aircraft.length = 0;

    aircraft.push({
        x: 190, y: 170, angle: 0,
        color: "#f8fafc", parked: false
    });

    aircraft.push({
        x: 480, y: 170, angle: 0,
        color: "#fbbf24", parked: false
    });

    aircraft.push({
        x: 770, y: 170, angle: 0,
        color: "#fb7185", parked: false
    });
}

function resetTraffic() {
    trafficVehicles[0].x = 300;
    trafficVehicles[1].x = 700;
    trafficVehicles[2].x = 500;
}

function resetAircraftForLevel() {
    createAircraft();
    resetTraffic();

    parkedCount = 0;
    attachedPlane = null;
    hookEnabled = false;

    tug.x = 480;
    tug.y = 390;
    tug.angle = -Math.PI / 2;
    tug.speed = 0;

    collisionCooldown = 0;
    collisionMessageTime = 0;
}

function resetGame() {
    currentLevel = 1;
    parkedCount = 0;
    timeLeft = levelTimes[0];

    gameOver = false;
    gameCompleted = false;
    gameStarted = false;
    lastTime = 0;

    resetAircraftForLevel();

    statusText.textContent = "Ready to start Level 1";
    menu.style.display = "block";
    instructions.style.display = "none";
}

document.addEventListener("keydown", function(e) {
    keys[e.key.toLowerCase()] = true;

    if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", " "].includes(e.key)) {
        e.preventDefault();
    }

    if (e.repeat || !gameStarted) return;

    if (e.key.toLowerCase() === "h") {
        hookEnabled = !hookEnabled;
        playSound(hookEnabled ? 600 : 350, 0.1);
    }

    if (e.key.toLowerCase() === "e") {
        toggleAircraftAttachment();
    }
});

document.addEventListener("keyup", function(e) {
    keys[e.key.toLowerCase()] = false;
});

function distance(x1, y1, x2, y2) {
    return Math.hypot(x2 - x1, y2 - y1);
}

function getHookPosition() {
    return {
        x: tug.x - Math.cos(tug.angle) * 38,
        y: tug.y - Math.sin(tug.angle) * 38
    };
}

function findNearbyPlane() {
    const hook = getHookPosition();
    let nearest = null;
    let nearestDistance = 65;

    for (const plane of aircraft) {
        if (plane.parked) continue;

        const d = distance(hook.x, hook.y, plane.x, plane.y);

        if (d < nearestDistance) {
            nearestDistance = d;
            nearest = plane;
        }
    }

    return nearest;
}

function toggleAircraftAttachment() {
    if (!gameStarted || gameOver || gameCompleted) return;

    if (attachedPlane) {
        const parked = tryParkAircraft(attachedPlane);
        attachedPlane = null;

        if (!parked) playSound(300, 0.12);
        return;
    }

    if (!hookEnabled) return;

    const plane = findNearbyPlane();

    if (plane) {
        attachedPlane = plane;
        playSound(750, 0.2);
    }
}

function tryParkAircraft(plane) {
    const zones = [
        { x: 120, y: 440, radius: 75 },
        { x: 840, y: 440, radius: 75 }
    ];

    for (const zone of zones) {
        if (distance(plane.x, plane.y, zone.x, zone.y) < zone.radius) {
            plane.parked = true;
            parkedCount++;
            playSound(950, 0.35);
            checkLevelProgress();
            return true;
        }
    }

    return false;
}

function checkLevelProgress() {
    const target = levelTargets[currentLevel - 1];

    if (parkedCount >= target) {
        playSound(1000, 0.5);

        if (currentLevel < 5) {
            currentLevel++;
            resetAircraftForLevel();
            timeLeft = levelTimes[currentLevel - 1];

            statusText.textContent =
                "Level " + currentLevel + " - New aircraft ready!";
        } else {
            gameCompleted = true;
            gameStarted = false;
            statusText.textContent = "Congratulations! All 5 Levels Completed!";
        }
    }
}

function updateTraffic(delta) {
    for (const vehicle of trafficVehicles) {
        vehicle.x += vehicle.speed * vehicle.direction * delta * 60;

        if (vehicle.x > 900) {
            vehicle.x = 900;
            vehicle.direction = -1;
        }

        if (vehicle.x < 60) {
            vehicle.x = 60;
            vehicle.direction = 1;
        }
    }
}

function checkCollisions() {
    if (collisionCooldown > 0) return;

    for (const vehicle of trafficVehicles) {
        const d = distance(tug.x, tug.y, vehicle.x, vehicle.y);

        if (d < 34) {
            tug.speed *= -0.25;
            timeLeft = Math.max(0, timeLeft - 5);

            collisionCooldown = 1.2;
            collisionMessageTime = 1.5;

            playSound(150, 0.4);
            statusText.textContent = "Collision! 5 seconds penalty!";
            return;
        }
    }
}

function update(delta) {
    if (!gameStarted || gameOver || gameCompleted) {
        updateEngineSound();
        return;
    }

    timeLeft -= delta;

    if (timeLeft <= 0) {
        timeLeft = 0;
        gameOver = true;
        gameStarted = false;

        statusText.textContent = "Game Over! Click Restart Game.";
        playSound(180, 0.7);
        updateEngineSound();
        return;
    }

    if (collisionCooldown > 0) collisionCooldown -= delta;

    if (collisionMessageTime > 0) {
        collisionMessageTime -= delta;

        if (collisionMessageTime <= 0) {
            statusText.textContent = "Level " + currentLevel + " - Game Running";
        }
    }

    updateTraffic(delta);

    const acceleration = 0.08;

    if (keys["w"] || keys["arrowup"]) tug.speed += acceleration;
    if (keys["s"] || keys["arrowdown"]) tug.speed -= acceleration;
    if (keys[" "]) tug.speed *= 0.88;

    tug.speed *= 0.97;

    const maxSpeed = attachedPlane ? 1.7 : tug.maxSpeed;
    tug.speed = Math.max(-1.8, Math.min(maxSpeed, tug.speed));

    if (Math.abs(tug.speed) > 0.05) {
        const steering = 0.045 * Math.sign(tug.speed);

        if (keys["a"] || keys["arrowleft"]) tug.angle -= steering;
        if (keys["d"] || keys["arrowright"]) tug.angle += steering;
    }

    tug.x += Math.cos(tug.angle) * tug.speed;
    tug.y += Math.sin(tug.angle) * tug.speed;

    tug.x = Math.max(35, Math.min(canvas.width - 35, tug.x));
    tug.y = Math.max(35, Math.min(canvas.height - 35, tug.y));

    if (attachedPlane) {
        const hook = getHookPosition();

        attachedPlane.x += (hook.x - attachedPlane.x) * 0.12;
        attachedPlane.y += (hook.y - attachedPlane.y) * 0.12;
        attachedPlane.angle = tug.angle;
    }

    checkCollisions();
    updateEngineSound();
}

function drawAirport() {
    ctx.fillStyle = "#64748b";
    ctx.fillRect(0, 0, canvas.width, canvas.height);

    ctx.strokeStyle = "#e2e8f0";
    ctx.lineWidth = 3;
    ctx.setLineDash([18, 14]);

    ctx.beginPath();
    ctx.moveTo(0, 270);
    ctx.lineTo(960, 270);
    ctx.stroke();

    ctx.setLineDash([]);

    ctx.fillStyle = "#334155";
    ctx.fillRect(0, 0, 960, 85);

    ctx.fillStyle = "#94a3b8";
    ctx.fillRect(0, 75, 960, 12);

    for (let x = 25; x < 950; x += 65) {
        ctx.fillStyle = "#7dd3fc";
        ctx.fillRect(x, 20, 42, 35);
    }

    drawGate(190, 115, "GATE A");
    drawGate(480, 115, "GATE B");
    drawGate(770, 115, "GATE C");

    drawParkingZone(120, 440, "PARK A");
    drawParkingZone(840, 440, "PARK B");
}

function drawGate(x, y, label) {
    ctx.strokeStyle = "#facc15";
    ctx.lineWidth = 3;
    ctx.strokeRect(x - 85, y - 25, 170, 80);

    ctx.fillStyle = "#facc15";
    ctx.font = "bold 15px Arial";
    ctx.fillText(label, x - 30, y - 35);
}

function drawParkingZone(x, y, label) {
    ctx.beginPath();
    ctx.arc(x, y, 75, 0, Math.PI * 2);

    ctx.fillStyle = "rgba(34,197,94,0.15)";
    ctx.fill();

    ctx.strokeStyle = "#22c55e";
    ctx.lineWidth = 3;
    ctx.stroke();

    ctx.fillStyle = "#ffffff";
    ctx.font = "bold 13px Arial";
    ctx.fillText(label, x - 25, y + 5);
}

function drawAircraft(plane) {
    if (plane.parked) return;

    ctx.save();
    ctx.translate(plane.x, plane.y);
    ctx.rotate(plane.angle);

    ctx.fillStyle = plane.color;
    ctx.fillRect(-13, -35, 26, 70);

    ctx.fillStyle = "#e2e8f0";
    ctx.fillRect(-7, -48, 14, 95);

    ctx.beginPath();
    ctx.moveTo(-7, -48);
    ctx.lineTo(0, -62);
    ctx.lineTo(7, -48);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = "#94a3b8";
    ctx.fillRect(-20, 32, 40, 10);

    ctx.restore();
}

function drawTrafficVehicle(vehicle) {
    ctx.save();
    ctx.translate(vehicle.x, vehicle.y);

    ctx.fillStyle = vehicle.color;
    ctx.fillRect(-19, -11, 38, 22);

    ctx.fillStyle = "#0f172a";
    ctx.fillRect(-9, -8, 18, 16);

    ctx.fillStyle = "#111827";
    ctx.fillRect(-15, -14, 9, 4);
    ctx.fillRect(6, -14, 9, 4);
    ctx.fillRect(-15, 10, 9, 4);
    ctx.fillRect(6, 10, 9, 4);

    ctx.restore();
}

function drawTug() {
    ctx.save();
    ctx.translate(tug.x, tug.y);
    ctx.rotate(tug.angle);

    ctx.fillStyle = "#f97316";
    ctx.fillRect(-22, -28, 44, 56);

    ctx.fillStyle = "#0f172a";
    ctx.fillRect(-16, -18, 32, 20);

    ctx.fillStyle = "#111827";
    ctx.fillRect(-27, -20, 7, 15);
    ctx.fillRect(20, -20, 7, 15);
    ctx.fillRect(-27, 12, 7, 15);
    ctx.fillRect(20, 12, 7, 15);

    ctx.fillStyle = "#fef08a";
    ctx.fillRect(-15, -30, 9, 5);
    ctx.fillRect(6, -30, 9, 5);

    ctx.restore();

    const hook = getHookPosition();

    ctx.beginPath();
    ctx.arc(hook.x, hook.y, 5, 0, Math.PI * 2);
    ctx.fillStyle = hookEnabled ? "#22c55e" : "#facc15";
    ctx.fill();

    if (attachedPlane) {
        ctx.strokeStyle = "#111827";
        ctx.lineWidth = 3;

        ctx.beginPath();
        ctx.moveTo(hook.x, hook.y);
        ctx.lineTo(attachedPlane.x, attachedPlane.y);
        ctx.stroke();
    }
}

function drawHUD() {
    const target = levelTargets[currentLevel - 1] || 3;

    ctx.fillStyle = "rgba(15,23,42,0.9)";
    ctx.fillRect(12, 95, 225, 145);

    ctx.fillStyle = "#ffffff";
    ctx.font = "bold 16px Arial";

    ctx.fillText("LEVEL: " + currentLevel + " / 5", 25, 120);
    ctx.fillText("Parked: " + parkedCount + " / " + target, 25, 147);
    ctx.fillText("Time: " + Math.ceil(timeLeft) + " sec", 25, 174);
    ctx.fillText("Hook: " + (hookEnabled ? "ON" : "OFF"), 25, 201);

    ctx.font = "14px Arial";

    ctx.fillText(
        attachedPlane ? "Aircraft: Towing" : "Aircraft: Not attached",
        25, 228
    );
}

function drawMessage(title, subtitle) {
    ctx.fillStyle = "rgba(15,23,42,0.82)";
    ctx.fillRect(220, 205, 520, 125);

    ctx.textAlign = "center";

    ctx.fillStyle = "#facc15";
    ctx.font = "bold 30px Arial";
    ctx.fillText(title, 480, 255);

    ctx.fillStyle = "#ffffff";
    ctx.font = "16px Arial";
    ctx.fillText(subtitle, 480, 290);

    ctx.textAlign = "left";
}

function draw() {
    drawAirport();

    for (const vehicle of trafficVehicles) {
        drawTrafficVehicle(vehicle);
    }

    for (const plane of aircraft) {
        drawAircraft(plane);
    }

    drawTug();
    drawHUD();

    if (collisionMessageTime > 0 && !gameOver && !gameCompleted) {
        drawMessage("COLLISION!", "5 seconds deducted from your timer");
    }

    if (gameOver) {
        drawMessage("GAME OVER", "Click Restart Game to try again");
    }

    if (gameCompleted) {
        drawMessage("MISSION COMPLETED!", "You completed all 5 airport levels!");
    }

    if (!gameStarted && !gameOver && !gameCompleted) {
        ctx.fillStyle = "rgba(15,23,42,0.55)";
        ctx.fillRect(0, 0, canvas.width, canvas.height);
    }
}

function gameLoop(timestamp) {
    if (!lastTime) lastTime = timestamp;

    const delta = Math.min((timestamp - lastTime) / 1000, 0.05);
    lastTime = timestamp;

    update(delta);
    draw();

    requestAnimationFrame(gameLoop);
}

createAircraft();
requestAnimationFrame(gameLoop);
</script>
</body>
</html>
"""

class GameHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML.encode("utf-8"))

    def log_message(self, format, *args):
        pass

def run_server():
    server = None

    for port in range(8774, 8790):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), GameHandler)
            print(f"G0774 Airport Tug running at http://localhost:{port}")

            threading.Timer(
                1,
                lambda p=port: webbrowser.open(f"http://localhost:{p}")
            ).start()
            break

        except OSError:
            continue

    if server is None:
        print("Could not find an available port.")
        return

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nGame server stopped.")
        server.server_close()

if __name__ == "__main__":
    run_server()
