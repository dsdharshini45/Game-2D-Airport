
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
h1 { color: #38bdf8; margin: 12px; }
#gameContainer { width: 960px; margin: auto; }
canvas {
    display: block;
    background: #263746;
    border: 3px solid #64748b;
    border-radius: 8px;
}
#controls { margin: 10px; color: #dbeafe; }
button {
    padding: 9px 16px;
    margin: 5px;
    border: 0;
    border-radius: 6px;
    background: #0284c7;
    color: white;
    cursor: pointer;
    font-weight: bold;
}
button:hover { background: #0369a1; }
.panel {
    position: fixed;
    z-index: 5;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    width: 390px;
    padding: 28px;
    border: 2px solid #38bdf8;
    border-radius: 14px;
    background: #0f172a;
    box-shadow: 0 0 30px #000;
}
.panel p { line-height: 1.6; color: #cbd5e1; }
#menu { display: block; }
#instructions, #pausePanel { display: none; }
</style>
</head>
<body>

<h1>G0774 AIRPORT TUG</h1>

<div id="menu" class="panel">
    <h2>Welcome to Airport Tug!</h2>
    <p>Transport aircraft safely to their parking zones.</p>
    <button onclick="startGame()">PLAY GAME</button>
    <button onclick="showInstructions()">INSTRUCTIONS</button>
</div>

<div id="instructions" class="panel">
    <h2>How to Play</h2>
    <p>W / Up Arrow – Move forward</p>
    <p>S / Down Arrow – Reverse</p>
    <p>A / D – Turn left and right</p>
    <p>H – Toggle tow hook</p>
    <p>E – Attach or detach aircraft</p>
    <p>Space – Brake</p>
    <p>P – Pause or resume</p>
    <p>Visit the fuel station to refill fuel.</p>
    <p>Visit the maintenance station to repair damage.</p>
    <button onclick="closeInstructions()">BACK</button>
</div>

<div id="pausePanel" class="panel">
    <h2>GAME PAUSED</h2>
    <button onclick="resumeGame()">RESUME</button>
    <button onclick="resetGame()">RESTART</button>
    <button onclick="goToMenu()">MAIN MENU</button>
</div>

<div id="gameContainer">
    <canvas id="game" width="960" height="540"></canvas>
</div>

<div id="controls">
    <button onclick="startGame()">Start / Resume</button>
    <button onclick="pauseGame()">Pause</button>
    <button onclick="resetGame()">Restart Game</button>
    <button onclick="toggleSound()">Sound ON</button>
    <p>Move: WASD / Arrows | Hook: H | Attach/Park: E | Brake: Space | Pause: P</p>
</div>

<script>
const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");

let gameStarted = false;
let paused = false;
let gameOver = false;
let gameCompleted = false;
let soundOn = true;
let audioContext = null;

let level = 1;
let parkedCount = 0;
let totalScore = 0;
let collisionCount = 0;
let timeLeft = 90;
let fuel = 100;
let damage = 0;
let lastTime = performance.now();
let collisionCooldown = 0;
let message = "";
let messageTimer = 0;

const levelTargets = [1, 1, 2, 2, 3];
const levelTimes = [90, 100, 110, 120, 130];

const fuelStation = { x: 480, y: 465, radius: 55 };
const repairStation = { x: 730, y: 465, radius: 55 };

let tug = {
    x: 480,
    y: 270,
    angle: -Math.PI / 2,
    speed: 0,
    maxSpeed: 3.2
};

let hookEnabled = false;
let attachedPlane = null;
let aircraft = [];
let traffic = [];

function createAircraft() {
    aircraft = [
        { x: 250, y: 150, color: "#facc15", parked: false },
        { x: 700, y: 150, color: "#f87171", parked: false },
        { x: 250, y: 420, color: "#a78bfa", parked: false }
    ];
}

function createTraffic() {
    traffic = [
        { x: 100, y: 300, speed: 1.4, direction: 1 },
        { x: 800, y: 350, speed: 1.1, direction: -1 },
        { x: 450, y: 240, speed: 0.9, direction: 1 }
    ];
}

function resetAircraftForLevel() {
    parkedCount = 0;
    attachedPlane = null;
    hookEnabled = false;
    tug.x = 480;
    tug.y = 270;
    tug.angle = -Math.PI / 2;
    tug.speed = 0;
    createAircraft();
    createTraffic();
}

function hidePanels() {
    document.getElementById("menu").style.display = "none";
    document.getElementById("instructions").style.display = "none";
    document.getElementById("pausePanel").style.display = "none";
}

function resetGame() {
    level = 1;
    parkedCount = 0;
    totalScore = 0;
    collisionCount = 0;
    timeLeft = levelTimes[0];
    fuel = 100;
    damage = 0;
    gameOver = false;
    gameCompleted = false;
    gameStarted = false;
    paused = false;
    collisionCooldown = 0;
    message = "";
    messageTimer = 0;

    resetAircraftForLevel();
    hidePanels();
    document.getElementById("menu").style.display = "block";
    document.getElementById("menu").querySelector("h2").textContent =
        "Welcome to Airport Tug!";
}

function startGame() {
    if (gameOver || gameCompleted) resetGame();

    hidePanels();
    gameStarted = true;
    paused = false;
    initializeAudio();
}

function pauseGame() {
    if (!gameStarted || gameOver || gameCompleted) return;

    gameStarted = false;
    paused = true;
    document.getElementById("pausePanel").style.display = "block";
}

function resumeGame() {
    if (!paused) return;

    hidePanels();
    paused = false;
    gameStarted = true;
    lastTime = performance.now();
}

function goToMenu() {
    gameStarted = false;
    paused = false;
    gameOver = false;
    gameCompleted = false;
    hidePanels();
    document.getElementById("menu").style.display = "block";
}

function showInstructions() {
    hidePanels();
    document.getElementById("instructions").style.display = "block";
}

function closeInstructions() {
    document.getElementById("instructions").style.display = "none";
    document.getElementById("menu").style.display = "block";
}

function toggleSound() {
    soundOn = !soundOn;
    document.querySelector("#controls button:nth-child(4)").textContent =
        soundOn ? "Sound ON" : "Sound OFF";
}

function initializeAudio() {
    if (!audioContext) {
        const AudioContextClass = window.AudioContext || window.webkitAudioContext;
        if (AudioContextClass) audioContext = new AudioContextClass();
    }
    if (audioContext && audioContext.state === "suspended") {
        audioContext.resume();
    }
}

function playSound(frequency = 440, duration = 0.12) {
    if (!soundOn || !audioContext) return;

    const oscillator = audioContext.createOscillator();
    const gain = audioContext.createGain();

    oscillator.frequency.value = frequency;
    oscillator.connect(gain);
    gain.connect(audioContext.destination);

    gain.gain.setValueAtTime(0.08, audioContext.currentTime);
    gain.gain.exponentialRampToValueAtTime(
        0.001, audioContext.currentTime + duration
    );

    oscillator.start();
    oscillator.stop(audioContext.currentTime + duration);
}

const keys = {};

document.addEventListener("keydown", function(event) {
    const key = event.key.toLowerCase();

    if (["arrowup", "arrowdown", "arrowleft", "arrowright", " "].includes(key)) {
        event.preventDefault();
    }

    if (key === "p") {
        if (gameStarted) pauseGame();
        else if (paused) resumeGame();
        return;
    }

    if (!gameStarted) return;

    keys[key] = true;

    if (key === "h") {
        hookEnabled = !hookEnabled;
        playSound(500);
        message = hookEnabled ? "Tow hook enabled" : "Tow hook disabled";
        messageTimer = 1.5;
    }

    if (key === "e") {
        toggleAircraftAttachment();
    }
});

document.addEventListener("keyup", function(event) {
    keys[event.key.toLowerCase()] = false;
});

function toggleAircraftAttachment() {
    if (attachedPlane) {
        tryParkAircraft();
        attachedPlane = null;
        tug.speed = 0;
        return;
    }

    if (!hookEnabled) {
        message = "Enable the tow hook first (H)";
        messageTimer = 1.5;
        return;
    }

    for (const plane of aircraft) {
        if (plane.parked) continue;

        const distance = Math.hypot(plane.x - tug.x, plane.y - tug.y);

        if (distance < 75) {
            attachedPlane = plane;
            playSound(650);
            message = "Aircraft attached!";
            messageTimer = 1.5;
            return;
        }
    }

    message = "No aircraft nearby";
    messageTimer = 1.5;
}

function tryParkAircraft() {
    if (!attachedPlane) return;

    const zones = [
        { x: 120, y: 440 },
        { x: 840, y: 440 }
    ];

    for (const zone of zones) {
        const distance = Math.hypot(
            attachedPlane.x - zone.x,
            attachedPlane.y - zone.y
        );

        if (distance < 75) {
            attachedPlane.parked = true;
            parkedCount++;
            totalScore += 100;
            playSound(850);

            message = "+100 POINTS! Aircraft parked";
            messageTimer = 2;

            checkLevelProgress();
            return;
        }
    }

    message = "Move aircraft into a parking zone!";
    messageTimer = 2;
}

function checkLevelProgress() {
    if (parkedCount < levelTargets[level - 1]) return;

    const timeBonus = Math.ceil(timeLeft) * 2;
    totalScore += timeBonus;

    message = "Level completed! Time bonus: +" + timeBonus;
    messageTimer = 2.5;
    playSound(900, 0.3);

    if (level >= 5) {
        gameCompleted = true;
        gameStarted = false;
        return;
    }

    level++;
    timeLeft = levelTimes[level - 1];
    resetAircraftForLevel();
}

function getRating() {
    if (totalScore >= 1400) return "GOLD";
    if (totalScore >= 900) return "SILVER";
    return "BRONZE";
}

function refillFuel() {
    const distance = Math.hypot(
        tug.x - fuelStation.x,
        tug.y - fuelStation.y
    );

    if (distance <= fuelStation.radius + 25) {
        fuel = 100;
        tug.speed = 0;
        message = "Fuel tank refilled!";
        messageTimer = 2;
        playSound(750);
    } else {
        message = "Move closer to the fuel station!";
        messageTimer = 2;
    }
}

function repairTug() {
    const distance = Math.hypot(
        tug.x - repairStation.x,
        tug.y - repairStation.y
    );

    if (distance <= repairStation.radius + 25) {
        damage = 0;
        tug.speed = 0;
        message = "Tug fully repaired!";
        messageTimer = 2;
        playSound(800);
    } else {
        message = "Move closer to the repair station!";
        messageTimer = 2;
    }
}

function update(delta) {
    if (!gameStarted || paused || gameOver || gameCompleted) return;

    timeLeft -= delta;

    if (timeLeft <= 0) {
        timeLeft = 0;
        gameOver = true;
        gameStarted = false;
        playSound(180, 0.5);
        return;
    }

    if (collisionCooldown > 0) collisionCooldown -= delta;
    if (messageTimer > 0) messageTimer -= delta;

    const movingForward = keys["arrowup"] || keys["w"];
    const movingBackward = keys["arrowdown"] || keys["s"];

    if ((movingForward || movingBackward) && fuel > 0) {
        fuel -= delta * 1.2;
        fuel = Math.max(0, fuel);
    }

    if (fuel <= 0) {
        tug.speed *= 0.9;
    } else if (movingForward) {
        tug.speed += 0.08;
    } else if (movingBackward) {
        tug.speed -= 0.07;
    } else {
        tug.speed *= 0.97;
    }

    const speedLimit = attachedPlane ? 1.7 : tug.maxSpeed;
    tug.speed = Math.max(-1.5, Math.min(speedLimit, tug.speed));

    if (keys[" "] || fuel <= 0) tug.speed *= 0.85;

    if (Math.abs(tug.speed) > 0.05 && fuel > 0 && damage < 100) {
        if (keys["arrowleft"] || keys["a"]) {
            tug.angle -= 0.045 * Math.sign(tug.speed);
        }
        if (keys["arrowright"] || keys["d"]) {
            tug.angle += 0.045 * Math.sign(tug.speed);
        }
    }

    if (damage >= 100) {
        tug.speed = 0;
        message = "TUG DAMAGED! Visit maintenance station";
        messageTimer = 0.5;
    }

    const damageSpeedFactor = 1 - damage / 200;
    tug.x += Math.cos(tug.angle) * tug.speed * damageSpeedFactor;
    tug.y += Math.sin(tug.angle) * tug.speed * damageSpeedFactor;

    tug.x = Math.max(30, Math.min(930, tug.x));
    tug.y = Math.max(80, Math.min(510, tug.y));

    if (attachedPlane) {
        attachedPlane.x = tug.x - Math.cos(tug.angle) * 65;
        attachedPlane.y = tug.y - Math.sin(tug.angle) * 65;
    }

    for (const vehicle of traffic) {
        vehicle.x += vehicle.speed * vehicle.direction;

        if (vehicle.x > 900 || vehicle.x < 60) {
            vehicle.direction *= -1;
        }

        const distance = Math.hypot(
            tug.x - vehicle.x,
            tug.y - vehicle.y
        );

        if (distance < 35 && collisionCooldown <= 0) {
            tug.speed *= -0.5;
            timeLeft = Math.max(0, timeLeft - 5);
            totalScore = Math.max(0, totalScore - 25);
            damage = Math.min(100, damage + 20);
            collisionCount++;
            collisionCooldown = 1.2;

            message = "Collision! Damage +20, Score -25";
            messageTimer = 2;
            playSound(130, 0.3);
        }
    }
}

function drawAirport() {
    ctx.fillStyle = "#263746";
    ctx.fillRect(0, 0, 960, 540);

    ctx.fillStyle = "#475569";
    ctx.fillRect(0, 60, 960, 420);

    ctx.fillStyle = "#64748b";
    ctx.fillRect(0, 205, 960, 170);

    ctx.strokeStyle = "#f8fafc";
    ctx.lineWidth = 3;
    ctx.setLineDash([20, 18]);
    ctx.beginPath();
    ctx.moveTo(0, 290);
    ctx.lineTo(960, 290);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = "#94a3b8";
    ctx.fillRect(0, 60, 960, 40);

    ctx.fillStyle = "#e2e8f0";
    ctx.font = "bold 20px Arial";
    ctx.fillText("AIRPORT TERMINAL", 350, 88);

    drawParkingZone(120, 440, "PARK A");
    drawParkingZone(840, 440, "PARK B");
    drawFuelStation();
    drawRepairStation();
}

function drawParkingZone(x, y, label) {
    ctx.beginPath();
    ctx.arc(x, y, 75, 0, Math.PI * 2);
    ctx.fillStyle = "rgba(34,197,94,0.15)";
    ctx.fill();
    ctx.strokeStyle = "#22c55e";
    ctx.lineWidth = 3;
    ctx.setLineDash([8, 6]);
    ctx.stroke();
    ctx.setLineDash([]);

    ctx.fillStyle = "#86efac";
    ctx.font = "bold 15px Arial";
    ctx.fillText(label, x - 28, y + 5);
}

function drawFuelStation() {
    ctx.fillStyle = "#facc15";
    ctx.fillRect(fuelStation.x - 28, fuelStation.y - 22, 56, 44);

    ctx.fillStyle = "#111827";
    ctx.fillRect(fuelStation.x - 16, fuelStation.y - 12, 32, 24);

    ctx.fillStyle = "white";
    ctx.font = "bold 12px Arial";
    ctx.fillText("FUEL", fuelStation.x - 15, fuelStation.y + 4);

    ctx.strokeStyle = "#facc15";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(fuelStation.x, fuelStation.y, fuelStation.radius, 0, Math.PI * 2);
    ctx.stroke();

    ctx.fillStyle = "#fde68a";
    ctx.font = "bold 13px Arial";
    ctx.fillText("FUEL STATION", fuelStation.x - 45, fuelStation.y + 42);
}

function drawRepairStation() {
    ctx.fillStyle = "#22c55e";
    ctx.fillRect(repairStation.x - 28, repairStation.y - 22, 56, 44);

    ctx.fillStyle = "#052e16";
    ctx.fillRect(repairStation.x - 16, repairStation.y - 12, 32, 24);

    ctx.fillStyle = "white";
    ctx.font = "bold 12px Arial";
    ctx.fillText("FIX", repairStation.x - 10, repairStation.y + 4);

    ctx.strokeStyle = "#22c55e";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(repairStation.x, repairStation.y, repairStation.radius, 0, Math.PI * 2);
    ctx.stroke();

    ctx.fillStyle = "#86efac";
    ctx.font = "bold 13px Arial";
    ctx.fillText("REPAIR STATION", repairStation.x - 55, repairStation.y + 42);
}

function drawAircraft(plane) {
    if (plane.parked) return;

    ctx.save();
    ctx.translate(plane.x, plane.y);
    ctx.fillStyle = plane.color;

    ctx.fillRect(-25, -8, 50, 16);

    ctx.beginPath();
    ctx.moveTo(-5, -8);
    ctx.lineTo(-20, -32);
    ctx.lineTo(8, -8);
    ctx.fill();

    ctx.beginPath();
    ctx.moveTo(-5, 8);
    ctx.lineTo(-20, 32);
    ctx.lineTo(8, 8);
    ctx.fill();

    ctx.fillRect(-23, -17, 12, 34);
    ctx.restore();
}

function drawTug() {
    ctx.save();
    ctx.translate(tug.x, tug.y);
    ctx.rotate(tug.angle);

    ctx.fillStyle = damage >= 60 ? "#dc2626" : "#f97316";
    ctx.fillRect(-20, -13, 40, 26);

    ctx.fillStyle = "#fed7aa";
    ctx.fillRect(0, -9, 13, 18);

    ctx.fillStyle = "#111827";
    ctx.fillRect(-13, -17, 10, 5);
    ctx.fillRect(-13, 12, 10, 5);

    ctx.restore();

    if (hookEnabled) {
        ctx.strokeStyle = "#facc15";
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(tug.x, tug.y);
        ctx.lineTo(
            tug.x - Math.cos(tug.angle) * 40,
            tug.y - Math.sin(tug.angle) * 40
        );
        ctx.stroke();
    }
}

function drawTraffic() {
    for (const vehicle of traffic) {
        ctx.fillStyle = "#38bdf8";
        ctx.fillRect(vehicle.x - 17, vehicle.y - 9, 34, 18);
        ctx.fillStyle = "#0f172a";
        ctx.fillRect(vehicle.x - 10, vehicle.y - 6, 9, 12);
    }
}

function drawHUD() {
    ctx.fillStyle = "rgba(15,23,42,0.9)";
    ctx.fillRect(12, 110, 245, 220);

    ctx.fillStyle = "white";
    ctx.font = "bold 16px Arial";
    ctx.fillText("LEVEL: " + level + " / 5", 25, 135);
    ctx.fillText("TIME: " + Math.ceil(timeLeft) + " sec", 25, 160);
    ctx.fillText("PARKED: " + parkedCount + " / " + levelTargets[level - 1], 25, 185);
    ctx.fillText("SCORE: " + totalScore, 25, 210);
    ctx.fillText("COLLISIONS: " + collisionCount, 25, 235);
    ctx.fillText("HOOK: " + (hookEnabled ? "ON" : "OFF"), 25, 260);

    ctx.fillStyle = "#334155";
    ctx.fillRect(25, 274, 190, 12);
    ctx.fillStyle = fuel > 25 ? "#22c55e" : "#ef4444";
    ctx.fillRect(25, 274, 190 * (fuel / 100), 12);

    ctx.fillStyle = "white";
    ctx.font = "bold 12px Arial";
    ctx.fillText("FUEL: " + Math.ceil(fuel) + "%", 25, 298);

    ctx.fillStyle = "#334155";
    ctx.fillRect(25, 307, 190, 12);
    ctx.fillStyle = damage < 60 ? "#22c55e" : "#ef4444";
    ctx.fillRect(25, 307, 190 * (damage / 100), 12);
    ctx.fillStyle = "white";
    ctx.fillText("DAMAGE: " + damage + "%", 25, 329);
}

function drawMessage(title, subtitle = "") {
    ctx.fillStyle = "rgba(0,0,0,0.75)";
    ctx.fillRect(210, 190, 540, 145);

    ctx.fillStyle = "#38bdf8";
    ctx.textAlign = "center";
    ctx.font = "bold 30px Arial";
    ctx.fillText(title, 480, 245);

    ctx.fillStyle = "white";
    ctx.font = "18px Arial";
    ctx.fillText(subtitle, 480, 285);
    ctx.textAlign = "left";
}

function draw() {
    drawAirport();

    for (const plane of aircraft) drawAircraft(plane);

    drawTraffic();
    drawTug();
    drawHUD();

    if (!gameStarted) {
        ctx.fillStyle = "rgba(0,0,0,0.25)";
        ctx.fillRect(0, 0, 960, 540);
    }

    if (messageTimer > 0 && gameStarted) {
        drawMessage(message);
    }

    if (fuel <= 20 && fuel > 0 && gameStarted) {
        drawMessage("LOW FUEL WARNING", "Visit the fuel station to refill");
    }

    if (damage >= 60 && damage < 100 && gameStarted) {
        drawMessage("DAMAGE WARNING", "Visit the repair station");
    }

    if (gameOver) {
        drawMessage(
            "TIME'S UP!",
            "Final Score: " + totalScore + " | Rating: " + getRating()
        );
    }

    if (gameCompleted) {
        drawMessage(
            "MISSION COMPLETED!",
            "Score: " + totalScore + " | Rating: " + getRating()
        );
    }
}

function gameLoop(now) {
    const delta = Math.min((now - lastTime) / 1000, 0.05);
    lastTime = now;

    update(delta);
    draw();

    requestAnimationFrame(gameLoop);
}

createAircraft();
createTraffic();

canvas.addEventListener("click", function(event) {
    if (!gameStarted) return;

    const rect = canvas.getBoundingClientRect();
    const mouseX = (event.clientX - rect.left) * canvas.width / rect.width;
    const mouseY = (event.clientY - rect.top) * canvas.height / rect.height;

    if (Math.hypot(mouseX - fuelStation.x, mouseY - fuelStation.y) < fuelStation.radius) {
        refillFuel();
    }

    if (Math.hypot(mouseX - repairStation.x, mouseY - repairStation.y) < repairStation.radius) {
        repairTug();
    }
});

document.addEventListener("keydown", function(event) {
    if (!gameStarted) return;

    if (event.key.toLowerCase() === "r") refillFuel();
    if (event.key.toLowerCase() === "m") repairTug();
});

requestAnimationFrame(gameLoop);
</script>
</body>
</html>
"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML.encode("utf-8"))

    def log_message(self, format, *args):
        pass


def open_game():
    for port in range(8774, 8790):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            url = f"http://127.0.0.1:{port}"
            print("G0774 Airport Tug is running at:", url)
            threading.Timer(1, lambda: webbrowser.open(url)).start()
            server.serve_forever()
            break
        except OSError:
            continue
    else:
        print("Could not find an available port.")


if __name__ == "__main__":
    open_game()
