
#!/usr/bin/env python3

import http.server
import threading
import webbrowser

HTML = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>G0774 - Airport Tug</title>

<style>
* {
    box-sizing: border-box;
}

body {
    margin: 0;
    background: #0a0e17;
    color: white;
    font-family: Arial, sans-serif;
    text-align: center;
    padding: 15px;
}

h1 {
    color: #fbbf24;
}

#game {
    width: 100%;
    max-width: 960px;
    margin: 15px auto;
    border: 2px solid #25304a;
    border-radius: 12px;
    overflow: hidden;
}

canvas {
    display: block;
    width: 100%;
    height: auto;
}

button {
    padding: 12px 24px;
    margin: 6px;
    border: 1px solid #fbbf24;
    border-radius: 8px;
    background: #131a2a;
    color: white;
    cursor: pointer;
}

button:hover {
    background: #fbbf24;
    color: black;
}

.help {
    color: #8c97b5;
    font-size: 13px;
    line-height: 1.7;
}
</style>
</head>

<body>

<h1>G0774 · Airport Tug</h1>
<p>Vehicle · Medium</p>

<div id="game">
    <canvas id="c" width="960" height="540"></canvas>
</div>

<div>
    <button onclick="startGame()">Start</button>
    <button onclick="restartGame()">Restart</button>
    <button onclick="showMenu()">Menu</button>
</div>

<p class="help">
    Arrow Keys or WASD to drive.
    <br>
    Up: Accelerate | Down: Reverse |
    Left: Turn Left | Right: Turn Right
</p>

<script>

const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");

let started = false;
let lastTime = 0;

const keys = {};

const tug = {
    x: 480,
    y: 490,
    angle: -Math.PI / 2,
    speed: 0,
    maxSpeed: 165,
    reverseSpeed: 80,
    acceleration: 230,
    braking: 280,
    friction: 3,
    rotation: 2.3
};

const aircraft = [
    {x:270, y:440, size:"s", color:"#38bdf8"},
    {x:680, y:440, size:"m", color:"#f472b6"},
    {x:460, y:360, size:"l", color:"#a3e635"}
];

const SZ = {
    s: {name:"Small Jet", scale:0.78},
    m: {name:"Medium Jet", scale:1},
    l: {name:"Cargo Plane", scale:1.24}
};

function drawPlane(a) {

    const z = SZ[a.size];

    ctx.save();
    ctx.translate(a.x, a.y);
    ctx.scale(z.scale, z.scale);

    // Shadow
    ctx.fillStyle = "#0007";
    ctx.beginPath();
    ctx.ellipse(6, 9, 52, 11, 0, 0, Math.PI * 2);
    ctx.fill();

    // Wings and tail
    ctx.fillStyle = "#cbd5e1";
    ctx.beginPath();

    ctx.moveTo(6, -6);
    ctx.lineTo(-14, -48);
    ctx.lineTo(-27, -48);
    ctx.lineTo(-12, -6);

    ctx.moveTo(6, 6);
    ctx.lineTo(-14, 48);
    ctx.lineTo(-27, 48);
    ctx.lineTo(-12, 6);

    ctx.moveTo(-38, -4);
    ctx.lineTo(-48, -20);
    ctx.lineTo(-54, -20);
    ctx.lineTo(-46, -4);

    ctx.moveTo(-38, 4);
    ctx.lineTo(-48, 20);
    ctx.lineTo(-54, 20);
    ctx.lineTo(-46, 4);

    ctx.fill();

    if (a.size === "l") {
        ctx.fillStyle = "#475569";
        ctx.fillRect(-10, -32, 12, 7);
        ctx.fillRect(-10, 25, 12, 7);
        ctx.fillRect(-4, -18, 14, 7);
        ctx.fillRect(-4, 11, 14, 7);
    }

    ctx.fillStyle = "#f1f5f9";
    ctx.beginPath();
    ctx.roundRect(-52, -8, 100, 16, 8);
    ctx.fill();

    ctx.fillStyle = a.color;
    ctx.fillRect(-34, -3, 60, 6);

    ctx.fillStyle = "#334155";
    ctx.beginPath();
    ctx.arc(40, 0, 4, 0, Math.PI * 2);
    ctx.fill();

    ctx.restore();
}

function drawTug() {

    ctx.save();

    ctx.translate(tug.x, tug.y);
    ctx.rotate(tug.angle);

    // Shadow
    ctx.fillStyle = "#0007";
    ctx.fillRect(-12, -6, 34, 22);

    // Body
    ctx.fillStyle = "#fbbf24";
    ctx.beginPath();
    ctx.roundRect(-16, -10, 32, 20, 5);
    ctx.fill();

    // Cabin
    ctx.fillStyle = "#1e293b";
    ctx.fillRect(2, -7, 8, 14);

    // Headlights
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(14, -8, 3, 4);
    ctx.fillRect(14, 4, 3, 4);

    // Wheels
    ctx.fillStyle = "#111827";
    ctx.fillRect(-12, -12, 7, 3);
    ctx.fillRect(7, -12, 7, 3);
    ctx.fillRect(-12, 9, 7, 3);
    ctx.fillRect(7, 9, 7, 3);

    ctx.restore();
}

function drawAirport() {

    ctx.fillStyle = "#192238";
    ctx.fillRect(0, 0, 960, 540);

    // Grid
    ctx.strokeStyle = "#202a40";

    for (let x = 0; x < 960; x += 40) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, 540);
        ctx.stroke();
    }

    for (let y = 0; y < 540; y += 40) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(960, y);
        ctx.stroke();
    }

    // Terminal
    ctx.fillStyle = "#080d18";
    ctx.fillRect(0, 0, 960, 150);

    ctx.fillStyle = "#fbbf24";

    for (let x = 20; x < 960; x += 40) {
        ctx.fillRect(x, 12, 20, 7);
    }

    // Gates
    [180, 630].forEach((x, i) => {

        ctx.strokeStyle =
            i === 0 ? "#38bdf8" : "#f472b6";

        ctx.lineWidth = 2;
        ctx.strokeRect(x, 30, 170, 95);

        ctx.fillStyle = "white";
        ctx.font = "bold 16px Arial";
        ctx.textAlign = "center";

        ctx.fillText(
            "GATE " + (i === 0 ? "A" : "B"),
            x + 85,
            85
        );
    });

    // Taxi lane
    ctx.fillStyle = "#232c44";
    ctx.fillRect(0, 270, 960, 65);

    ctx.strokeStyle = "#fbbf24";
    ctx.setLineDash([15, 15]);

    ctx.beginPath();
    ctx.moveTo(0, 302);
    ctx.lineTo(960, 302);
    ctx.stroke();

    ctx.setLineDash([]);

    // Aircraft
    aircraft.forEach(drawPlane);

    // Tug
    drawTug();

    // Airport title
    ctx.fillStyle = "white";
    ctx.font = "bold 24px Arial";
    ctx.textAlign = "center";
    ctx.fillText("AIRPORT APRON", 480, 205);

    // HUD
    ctx.fillStyle = "#0009";
    ctx.fillRect(10, 495, 940, 35);

    ctx.textAlign = "left";
    ctx.font = "bold 14px Arial";
    ctx.fillStyle = "#fbbf24";

    ctx.fillText(
        "TUG SPEED: " + Math.abs(tug.speed).toFixed(0),
        25,
        518
    );

    ctx.fillStyle = "#e8ecf8";
    ctx.fillText(
        tug.speed < -1 ? "REVERSE" :
        tug.speed > 1 ? "FORWARD" : "STOPPED",
        200,
        518
    );

    if (!started) {
        ctx.fillStyle = "#fbbf24";
        ctx.textAlign = "center";
        ctx.fillText("PRESS START TO BEGIN", 480, 235);
    }
}

// Improved movement physics
function updateTug(dt) {

    const up = keys.ArrowUp || keys.w;
    const down = keys.ArrowDown || keys.s;
    const left = keys.ArrowLeft || keys.a;
    const right = keys.ArrowRight || keys.d;

    // Acceleration and braking
    if (up) {

        if (tug.speed < 0) {
            tug.speed = Math.min(
                0,
                tug.speed + tug.braking * dt
            );
        } else {
            tug.speed += tug.acceleration * dt;
        }

    } else if (down) {

        if (tug.speed > 0) {
            tug.speed = Math.max(
                0,
                tug.speed - tug.braking * dt
            );
        } else {
            tug.speed -= tug.acceleration * dt;
        }

    } else {

        // Natural friction
        const friction = tug.friction * dt;

        if (tug.speed > 0) {
            tug.speed = Math.max(
                0,
                tug.speed - friction * 35
            );
        } else if (tug.speed < 0) {
            tug.speed = Math.min(
                0,
                tug.speed + friction * 35
            );
        }
    }

    // Speed limits
    tug.speed = Math.max(
        -tug.reverseSpeed,
        Math.min(tug.maxSpeed, tug.speed)
    );

    // Steering
    const steering =
        (right ? 1 : 0) - (left ? 1 : 0);

    const speedFactor = Math.min(
        1,
        Math.abs(tug.speed) / 70
    );

    tug.angle +=
        steering *
        tug.rotation *
        speedFactor *
        Math.sign(tug.speed) *
        dt;

    // Calculate movement
    const vx = Math.cos(tug.angle) * tug.speed;
    const vy = Math.sin(tug.angle) * tug.speed;

    tug.x += vx * dt;
    tug.y += vy * dt;

    // Airport boundaries
    tug.x = Math.max(16, Math.min(944, tug.x));
    tug.y = Math.max(16, Math.min(524, tug.y));

    // Stop movement at boundary
    if (tug.x <= 16 || tug.x >= 944) {
        tug.speed = 0;
    }

    if (tug.y <= 16 || tug.y >= 524) {
        tug.speed = 0;
    }
}

// Main animation loop
function gameLoop(timestamp) {

    const dt = lastTime
        ? Math.min(0.05, (timestamp - lastTime) / 1000)
        : 0;

    lastTime = timestamp;

    if (started) {
        updateTug(dt);
    }

    drawAirport();

    requestAnimationFrame(gameLoop);
}

// Controls
function normalizeKey(key) {
    return key.length === 1 ? key.toLowerCase() : key;
}

window.addEventListener("keydown", function(e) {

    const key = normalizeKey(e.key);

    if (key.startsWith("Arrow")) {
        e.preventDefault();
    }

    keys[key] = true;
});

window.addEventListener("keyup", function(e) {
    delete keys[normalizeKey(e.key)];
});

window.addEventListener("blur", function() {
    Object.keys(keys).forEach(key => delete keys[key]);
});

// Buttons
function startGame() {
    started = true;
}

function restartGame() {

    tug.x = 480;
    tug.y = 490;
    tug.angle = -Math.PI / 2;
    tug.speed = 0;

    started = false;
}

function showMenu() {
    restartGame();
}

// Start
requestAnimationFrame(gameLoop);

</script>
</body>
</html>
"""


class Handler(http.server.BaseHTTPRequestHandler):

    def do_GET(self):

        data = HTML.encode("utf-8")

        self.send_response(200)

        self.send_header(
            "Content-Type",
            "text/html; charset=utf-8"
        )

        self.send_header(
            "Content-Length",
            str(len(data))
        )

        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def main():

    http.server.ThreadingHTTPServer.allow_reuse_address = True

    for port in range(8774, 8790):
        try:
            server = http.server.ThreadingHTTPServer(
                ("127.0.0.1", port),
                Handler
            )
            break
        except OSError:
            continue
    else:
        raise SystemExit("No free port found.")

    url = f"http://127.0.0.1:{port}"

    print(f"Airport Tug running at {url}")

    threading.Timer(
        0.6,
        lambda: webbrowser.open(url)
    ).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nAirport Tug stopped.")


if __name__ == "__main__":
    main()
