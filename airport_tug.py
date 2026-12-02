
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import webbrowser
import time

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
    background: #172638;
}
.controls {
    margin: 10px;
    color: #cbd5e1;
}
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
    Arrow Keys / WASD – Move |
    H – Connect / Disconnect Tow Hook
</div>

<div>
    <button onclick="startGame()">Start</button>
    <button onclick="resetGame()">Restart</button>
</div>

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
let gameStarted = true;

const keys = {};

const planes = [
    {x: 270, y: 440, size: "s", color: "#38bdf8"},
    {x: 680, y: 440, size: "m", color: "#f472b6"},
    {x: 460, y: 360, size: "l", color: "#a3e635"}
];

document.addEventListener("keydown", function(e) {
    keys[e.key.toLowerCase()] = true;

    if (e.key.toLowerCase() === "h" && !e.repeat) {
        hookConnected = !hookConnected;
    }
});

document.addEventListener("keyup", function(e) {
    keys[e.key.toLowerCase()] = false;
});

function drawAirport() {
    ctx.fillStyle = "#26384a";
    ctx.fillRect(0, 0, 960, 540);

    // Airport terminal
    ctx.fillStyle = "#475569";
    ctx.fillRect(100, 35, 760, 105);

    ctx.fillStyle = "#94a3b8";
    ctx.fillRect(120, 55, 720, 12);

    // Terminal windows
    for (let x = 140; x < 830; x += 75) {
        ctx.fillStyle = "#7dd3fc";
        ctx.fillRect(x, 80, 45, 35);
    }

    // Taxi lane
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

    // Gates
    drawGate(180, 185, "GATE A");
    drawGate(630, 185, "GATE B");

    // Parking markings
    ctx.strokeStyle = "#e2e8f0";
    ctx.lineWidth = 2;
    ctx.strokeRect(120, 340, 180, 125);
    ctx.strokeRect(600, 340, 180, 125);

    ctx.fillStyle = "#e2e8f0";
    ctx.font = "15px Arial";
    ctx.fillText("AIRCRAFT PARKING", 125, 485);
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

    let scale = plane.size === "s" ? 0.7 :
                plane.size === "m" ? 1 : 1.3;

    ctx.scale(scale, scale);

    ctx.fillStyle = plane.color;

    // Fuselage
    ctx.beginPath();
    ctx.ellipse(0, 0, 48, 10, 0, 0, Math.PI * 2);
    ctx.fill();

    // Wings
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

    // Tail
    ctx.fillRect(-42, -20, 13, 40);

    ctx.restore();
}

function drawTug() {
    ctx.save();
    ctx.translate(tug.x, tug.y);
    ctx.rotate(tug.angle);

    // Tug body
    ctx.fillStyle = "#facc15";
    ctx.fillRect(-22, -15, 44, 30);

    // Cabin
    ctx.fillStyle = "#0f172a";
    ctx.fillRect(-5, -12, 17, 24);

    // Wheels
    ctx.fillStyle = "#020617";
    ctx.fillRect(-17, -19, 10, 5);
    ctx.fillRect(8, -19, 10, 5);
    ctx.fillRect(-17, 14, 10, 5);
    ctx.fillRect(8, 14, 10, 5);

    // Front lights
    ctx.fillStyle = "#fef08a";
    ctx.fillRect(18, -10, 5, 7);
    ctx.fillRect(18, 3, 5, 7);

    // Tow hook behind tug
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

function updateTug(dt) {
    const acceleration = 230;
    const maxSpeed = 165;
    const reverseSpeed = -80;

    if (keys["arrowup"] || keys["w"]) {
        tug.speed += acceleration * dt;
    } else if (keys["arrowdown"] || keys["s"]) {
        tug.speed -= acceleration * dt;
    } else {
        tug.speed *= Math.pow(0.04, dt);
    }

    tug.speed = Math.max(reverseSpeed, Math.min(maxSpeed, tug.speed));

    if (keys[" "]) {
        tug.speed *= Math.pow(0.01, dt);
    }

    if (Math.abs(tug.speed) > 2) {
        let direction = tug.speed >= 0 ? 1 : -1;

        if (keys["arrowleft"] || keys["a"]) {
            tug.angle -= 2.3 * dt * direction;
        }

        if (keys["arrowright"] || keys["d"]) {
            tug.angle += 2.3 * dt * direction;
        }
    }

    tug.x += Math.cos(tug.angle) * tug.speed * dt;
    tug.y += Math.sin(tug.angle) * tug.speed * dt;

    tug.x = Math.max(30, Math.min(930, tug.x));
    tug.y = Math.max(160, Math.min(510, tug.y));
}

function drawHUD() {
    ctx.fillStyle = "rgba(15, 23, 42, 0.9)";
    ctx.fillRect(15, 15, 220, 75);

    ctx.fillStyle = "white";
    ctx.font = "16px Arial";
    ctx.fillText("Speed: " + Math.abs(Math.round(tug.speed)), 28, 42);

    ctx.fillStyle = hookConnected ? "#4ade80" : "#facc15";
    ctx.fillText(
        "Tow Hook: " + (hookConnected ? "CONNECTED" : "DISCONNECTED"),
        28, 68
    );

    ctx.fillStyle = "#cbd5e1";
    ctx.font = "13px Arial";
    ctx.fillText("Press H to toggle hook", 28, 86);
}

function draw() {
    drawAirport();

    planes.forEach(drawPlane);
    drawTug();
    drawHUD();
}

let previousTime = 0;

function gameLoop(timestamp) {
    let dt = (timestamp - previousTime) / 1000;
    previousTime = timestamp;

    dt = Math.min(dt || 0, 0.04);

    if (gameStarted) {
        updateTug(dt);
    }

    draw();
    requestAnimationFrame(gameLoop);
}

function startGame() {
    gameStarted = true;
}

function resetGame() {
    tug.x = 480;
    tug.y = 460;
    tug.angle = -Math.PI / 2;
    tug.speed = 0;
    hookConnected = false;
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
            threading.Timer(1, lambda: webbrowser.open(
                f"http://127.0.0.1:{port}"
            )).start()
            server.serve_forever()
            break
        except OSError:
            continue

if __name__ == "__main__":
    run_server()
