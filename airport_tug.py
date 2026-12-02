
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import webbrowser

HTML = r"""
<!DOCTYPE html>
<html>
<head>
<title>G0774 Airport Tug</title>
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    background: #07111f;
    color: white;
    font-family: Arial, sans-serif;
    text-align: center;
}
h2 { margin: 12px; }
canvas {
    display: block;
    margin: 10px auto;
    width: min(960px, 98vw);
    border: 3px solid #334155;
    border-radius: 10px;
}
.controls { color: #cbd5e1; margin: 10px; }
button {
    padding: 10px 20px;
    margin: 5px;
    border: 0;
    border-radius: 6px;
    background: #2563eb;
    color: white;
    cursor: pointer;
}
</style>
</head>
<body>

<h2>G0774 – Airport Tug</h2>
<canvas id="game" width="960" height="540"></canvas>

<div class="controls">
    WASD / Arrow Keys: Move |
    H: Tow Hook |
    E: Attach / Detach Aircraft
</div>

<button onclick="startGame()">Start</button>
<button onclick="resetGame()">Restart</button>

<script>
const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");

let tug = {
    x: 480,
    y: 460,
    angle: -Math.PI / 2,
    speed: 0
};

let hookConnected = false;
let attachedPlane = null;
let gameStarted = true;

let currentLevel = 1;
let parkedCount = 0;
let levelMessage = "";
let messageTimer = 0;
let gameCompleted = false;
let gameOver = false;

const levelTargets = [1, 2, 2, 3, 3];
const levelTimeLimits = [90, 100, 110, 120, 130];
let remainingTime = levelTimeLimits[0];

const keys = {};

const planes = [
    {x: 270, y: 440, color: "#38bdf8", scale: 0.7, angle: 0, parked: false},
    {x: 680, y: 440, color: "#f472b6", scale: 1, angle: 0, parked: false},
    {x: 460, y: 360, color: "#a3e635", scale: 1.3, angle: 0, parked: false}
];

const parkingZones = [
    {x: 180, y: 405, name: "GATE A"},
    {x: 690, y: 405, name: "GATE B"}
];

document.addEventListener("keydown", function(e) {
    const key = e.key.toLowerCase();
    keys[key] = true;

    if (key === "h" && !e.repeat && !gameOver && !gameCompleted) {
        hookConnected = !hookConnected;
        if (!hookConnected) attachedPlane = null;
    }

    if (key === "e" && !e.repeat && !gameOver && !gameCompleted) {
        toggleAircraftAttachment();
    }
});

document.addEventListener("keyup", function(e) {
    keys[e.key.toLowerCase()] = false;
});

function drawAirport() {
    ctx.fillStyle = "#26384a";
    ctx.fillRect(0, 0, 960, 540);

    ctx.fillStyle = "#475569";
    ctx.fillRect(100, 35, 760, 105);

    ctx.fillStyle = "#94a3b8";
    ctx.fillRect(120, 55, 720, 12);

    for (let x = 140; x < 830; x += 75) {
        ctx.fillStyle = "#7dd3fc";
        ctx.fillRect(x, 80, 45, 35);
    }

    ctx.fillStyle = "#64748b";
    ctx.fillRect(0, 250, 960, 65);

    ctx.strokeStyle = "#facc15";
    ctx.lineWidth = 3;
    ctx.setLineDash([25, 20]);
    ctx.beginPath();
    ctx.moveTo(0, 282);
    ctx.lineTo(960, 282);
    ctx.stroke();
    ctx.setLineDash([]);

    drawGate(180, 185, "GATE A");
    drawGate(630, 185, "GATE B");

    parkingZones.forEach(zone => {
        ctx.strokeStyle = "#4ade80";
        ctx.lineWidth = 3;
        ctx.setLineDash([10, 6]);
        ctx.strokeRect(zone.x - 75, zone.y - 55, 150, 110);
        ctx.setLineDash([]);

        ctx.fillStyle = "#4ade80";
        ctx.font = "bold 14px Arial";
        ctx.fillText(zone.name, zone.x - 35, zone.y + 70);
    });
}

function drawGate(x, y, label) {
    ctx.fillStyle = "#1e293b";
    ctx.fillRect(x, y, 150, 55);
    ctx.fillStyle = "#facc15";
    ctx.font = "bold 17px Arial";
    ctx.fillText(label, x + 38, y + 33);
}

function drawPlane(plane) {
    ctx.save();
    ctx.translate(plane.x, plane.y);
    ctx.rotate(plane.angle);
    ctx.scale(plane.scale, plane.scale);

    ctx.fillStyle = plane.color;

    ctx.beginPath();
    ctx.ellipse(0, 0, 48, 10, 0, 0, Math.PI * 2);
    ctx.fill();

    ctx.beginPath();
    ctx.moveTo(-8, -5);
    ctx.lineTo(5, -38);
    ctx.lineTo(18, -38);
    ctx.lineTo(12, -5);
    ctx.fill();

    ctx.beginPath();
    ctx.moveTo(-8, 5);
    ctx.lineTo(5, 38);
    ctx.lineTo(18, 38);
    ctx.lineTo(12, 5);
    ctx.fill();

    ctx.fillRect(-42, -20, 13, 40);
    ctx.restore();

    if (plane.parked) {
        ctx.fillStyle = "#4ade80";
        ctx.font = "bold 14px Arial";
        ctx.fillText("PARKED", plane.x - 25, plane.y - 35);
    }
}

function drawTug() {
    ctx.save();
    ctx.translate(tug.x, tug.y);
    ctx.rotate(tug.angle);

    ctx.fillStyle = "#facc15";
    ctx.fillRect(-22, -15, 44, 30);

    ctx.fillStyle = "#0f172a";
    ctx.fillRect(-5, -12, 17, 24);

    ctx.fillStyle = "#020617";
    ctx.fillRect(-17, -19, 10, 5);
    ctx.fillRect(8, -19, 10, 5);
    ctx.fillRect(-17, 14, 10, 5);
    ctx.fillRect(8, 14, 10, 5);

    ctx.fillStyle = "#fef08a";
    ctx.fillRect(18, -10, 5, 7);
    ctx.fillRect(18, 3, 5, 7);

    ctx.strokeStyle = hookConnected ? "#22c55e" : "#f8fafc";
    ctx.lineWidth = 4;
    ctx.beginPath();
    ctx.moveTo(-22, 0);
    ctx.lineTo(-39, 0);
    ctx.stroke();

    ctx.fillStyle = hookConnected ? "#22c55e" : "#f8fafc";
    ctx.beginPath();
    ctx.arc(-41, 0, 5, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();
}

function getHookPosition() {
    return {
        x: tug.x - Math.cos(tug.angle) * 42,
        y: tug.y - Math.sin(tug.angle) * 42
    };
}

function findNearbyPlane() {
    const hook = getHookPosition();

    for (const plane of planes) {
        if (plane === attachedPlane || plane.parked) continue;

        const dx = plane.x - hook.x;
        const dy = plane.y - hook.y;

        if (Math.sqrt(dx * dx + dy * dy) < 65) {
            return plane;
        }
    }

    return null;
}

function toggleAircraftAttachment() {
    if (attachedPlane) {
        tryParkAircraft();
        attachedPlane = null;
        return;
    }

    if (!hookConnected) {
        showMessage("Connect the tow hook first!");
        return;
    }

    const nearby = findNearbyPlane();

    if (nearby) {
        attachedPlane = nearby;
        attachedPlane.angle = tug.angle;
        showMessage("Aircraft attached!");
    } else {
        showMessage("Move closer to an aircraft!");
    }
}

function updateAttachedPlane(dt) {
    if (!attachedPlane) return;

    const targetX = tug.x - Math.cos(tug.angle) * 105;
    const targetY = tug.y - Math.sin(tug.angle) * 105;

    const followSpeed = Math.min(1, dt * 5);

    attachedPlane.x += (targetX - attachedPlane.x) * followSpeed;
    attachedPlane.y += (targetY - attachedPlane.y) * followSpeed;

    let difference = tug.angle - attachedPlane.angle;

    while (difference > Math.PI) difference -= Math.PI * 2;
    while (difference < -Math.PI) difference += Math.PI * 2;

    attachedPlane.angle += difference * followSpeed;
}

function tryParkAircraft() {
    if (!attachedPlane) return;

    for (const zone of parkingZones) {
        const dx = attachedPlane.x - zone.x;
        const dy = attachedPlane.y - zone.y;
        const distance = Math.sqrt(dx * dx + dy * dy);

        if (distance < 75) {
            attachedPlane.x = zone.x;
            attachedPlane.y = zone.y;
            attachedPlane.parked = true;

            parkedCount++;
            showMessage("Aircraft parked at " + zone.name + "!");
            checkLevelProgress();
            return;
        }
    }

    showMessage("Move the aircraft into a parking zone!");
}

function checkLevelProgress() {
    const target = levelTargets[currentLevel - 1];

    if (parkedCount >= target) {
        if (currentLevel < 5) {
            currentLevel++;
            parkedCount = 0;
            remainingTime = levelTimeLimits[currentLevel - 1];
            showMessage("Level " + (currentLevel - 1) + " completed! Level " + currentLevel + " started!");
        } else {
            gameCompleted = true;
            showMessage("Congratulations! All 5 levels completed!");
        }
    }
}

function showMessage(message) {
    levelMessage = message;
    messageTimer = 4;
}

function updateTug(dt) {
    if (gameOver || gameCompleted) return;

    remainingTime -= dt;

    if (remainingTime <= 0) {
        remainingTime = 0;
        gameOver = true;
        attachedPlane = null;
        tug.speed = 0;
        showMessage("TIME UP! Restart the game.");
        return;
    }

    const acceleration = attachedPlane ? 120 : 230;
    const maxSpeed = attachedPlane ? 85 : 165;

    if (keys["arrowup"] || keys["w"]) {
        tug.speed += acceleration * dt;
    } else if (keys["arrowdown"] || keys["s"]) {
        tug.speed -= acceleration * dt;
    } else {
        tug.speed *= Math.pow(0.04, dt);
    }

    tug.speed = Math.max(-60, Math.min(maxSpeed, tug.speed));

    if (keys[" "]) tug.speed *= Math.pow(0.01, dt);

    if (Math.abs(tug.speed) > 2) {
        const direction = tug.speed >= 0 ? 1 : -1;
        const steering = attachedPlane ? 1.5 : 2.3;

        if (keys["arrowleft"] || keys["a"]) {
            tug.angle -= steering * dt * direction;
        }

        if (keys["arrowright"] || keys["d"]) {
            tug.angle += steering * dt * direction;
        }
    }

    tug.x += Math.cos(tug.angle) * tug.speed * dt;
    tug.y += Math.sin(tug.angle) * tug.speed * dt;

    tug.x = Math.max(30, Math.min(930, tug.x));
    tug.y = Math.max(160, Math.min(510, tug.y));

    updateAttachedPlane(dt);

    if (messageTimer > 0) messageTimer -= dt;
}

function drawHUD() {
    ctx.fillStyle = "rgba(15, 23, 42, 0.92)";
    ctx.fillRect(15, 15, 300, 190);

    ctx.font = "15px Arial";
    ctx.fillStyle = "white";
    ctx.fillText("LEVEL: " + currentLevel + " / 5", 28, 40);

    ctx.fillText(
        "Time: " + Math.ceil(remainingTime) + " seconds",
        28, 65
    );

    ctx.fillText(
        "Parking Target: " + levelTargets[currentLevel - 1],
        28, 90
    );

    ctx.fillText("Parked: " + parkedCount, 28, 115);

    ctx.fillStyle = hookConnected ? "#4ade80" : "#facc15";
    ctx.fillText("Tow Hook: " + (hookConnected ? "CONNECTED" : "DISCONNECTED"), 28, 140);

    ctx.fillStyle = attachedPlane ? "#4ade80" : "#cbd5e1";
    ctx.fillText("Aircraft: " + (attachedPlane ? "TOWING" : "NOT ATTACHED"), 28, 165);

    ctx.fillStyle = "#cbd5e1";
    ctx.font = "13px Arial";
    ctx.fillText("H: Hook | E: Attach / Detach", 28, 190);

    if (levelMessage && messageTimer > 0) {
        ctx.fillStyle = "#0f172a";
        ctx.fillRect(320, 15, 620, 42);

        ctx.fillStyle = "#4ade80";
        ctx.font = "bold 16px Arial";
        ctx.fillText(levelMessage, 335, 42);
    }

    if (gameOver || gameCompleted) {
        ctx.fillStyle = "rgba(0, 0, 0, 0.82)";
        ctx.fillRect(250, 200, 460, 130);

        ctx.fillStyle = gameCompleted ? "#4ade80" : "#f87171";
        ctx.font = "bold 28px Arial";
        ctx.fillText(
            gameCompleted ? "GAME COMPLETED!" : "TIME UP!",
            360, 255
        );

        ctx.fillStyle = "white";
        ctx.font = "18px Arial";
        ctx.fillText(
            gameCompleted ? "You completed all 5 levels!" : "Press Restart to try again.",
            340, 290
        );
    }
}

function draw() {
    drawAirport();
    planes.forEach(drawPlane);
    drawTug();
    drawHUD();

    if (hookConnected && !attachedPlane && findNearbyPlane()) {
        ctx.fillStyle = "#4ade80";
        ctx.font = "16px Arial";
        ctx.fillText("Press E to attach aircraft", 350, 170);
    }
}

let previousTime = 0;

function gameLoop(timestamp) {
    let dt = (timestamp - previousTime) / 1000;
    previousTime = timestamp;
    dt = Math.min(dt || 0, 0.04);

    if (gameStarted) updateTug(dt);

    draw();
    requestAnimationFrame(gameLoop);
}

function startGame() {
    gameStarted = true;
    if (gameOver) resetGame();
}

function resetGame() {
    tug.x = 480;
    tug.y = 460;
    tug.angle = -Math.PI / 2;
    tug.speed = 0;

    hookConnected = false;
    attachedPlane = null;
    currentLevel = 1;
    parkedCount = 0;
    levelMessage = "";
    messageTimer = 0;
    gameCompleted = false;
    gameOver = false;
    remainingTime = levelTimeLimits[0];

    planes[0].x = 270;
    planes[0].y = 440;
    planes[0].angle = 0;
    planes[0].parked = false;

    planes[1].x = 680;
    planes[1].y = 440;
    planes[1].angle = 0;
    planes[1].parked = false;

    planes[2].x = 460;
    planes[2].y = 360;
    planes[2].angle = 0;
    planes[2].parked = false;

    gameStarted = true;
}

requestAnimationFrame(gameLoop);
</script>
</body>
</html>
"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-type", "text/html")
        self.end_headers()
        self.wfile.write(HTML.encode("utf-8"))

def run_server():
    for port in range(8774, 8790):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            print(f"Airport Tug running at http://127.0.0.1:{port}")
            threading.Timer(
                1, lambda: webbrowser.open(f"http://127.0.0.1:{port}")
            ).start()
            server.serve_forever()
            break
        except OSError:
            continue

if __name__ == "__main__":
    run_server()
