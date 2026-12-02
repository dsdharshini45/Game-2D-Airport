
#!/usr/bin/env python3

import http.server
import socketserver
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
<button onclick="location.reload()">Restart</button>
<button onclick="showMenu()">Menu</button>
</div>

<script>
const canvas = document.getElementById("c");
const ctx = canvas.getContext("2d");

let started = false;

function drawAirport() {

    ctx.fillStyle = "#192238";
    ctx.fillRect(0, 0, 960, 540);

    // Terminal
    ctx.fillStyle = "#080d18";
    ctx.fillRect(0, 0, 960, 150);

    ctx.fillStyle = "#fbbf24";

    for (let x = 20; x < 960; x += 40) {
        ctx.fillRect(x, 12, 20, 7);
    }

    // Aircraft gates
    [180, 630].forEach((x, i) => {
        ctx.strokeStyle = i === 0 ? "#38bdf8" : "#f472b6";
        ctx.lineWidth = 2;
        ctx.strokeRect(x, 30, 170, 95);

        ctx.fillStyle = "white";
        ctx.font = "16px Arial";
        ctx.fillText("GATE " + (i === 0 ? "A" : "B"), x + 55, 85);
    });

    // Taxi lanes
    ctx.fillStyle = "#232c44";
    ctx.fillRect(0, 270, 960, 65);

    ctx.strokeStyle = "#fbbf24";
    ctx.setLineDash([15, 15]);
    ctx.beginPath();
    ctx.moveTo(0, 302);
    ctx.lineTo(960, 302);
    ctx.stroke();
    ctx.setLineDash([]);

    // Airport tug
    ctx.save();
    ctx.translate(480, 440);

    ctx.fillStyle = "#fbbf24";
    ctx.fillRect(-18, -12, 36, 24);

    ctx.fillStyle = "#1e293b";
    ctx.fillRect(0, -8, 12, 16);

    ctx.restore();

    // Game title
    ctx.fillStyle = "#ffffff";
    ctx.font = "bold 28px Arial";
    ctx.textAlign = "center";
    ctx.fillText("AIRPORT APRON", 480, 205);

    if (!started) {
        ctx.font = "17px Arial";
        ctx.fillStyle = "#fbbf24";
        ctx.fillText("Press START to begin", 480, 235);
    }
}

function startGame() {
    started = true;
    drawAirport();
}

function showMenu() {
    started = false;
    drawAirport();
}

drawAirport();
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
