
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
*{box-sizing:border-box}
body{margin:0;background:#0a0e17;color:white;font-family:Arial,sans-serif;text-align:center;padding:15px}
h1{color:#fbbf24}
#game{width:100%;max-width:960px;margin:15px auto;border:2px solid #25304a;border-radius:12px;overflow:hidden}
canvas{display:block;width:100%;height:auto}
button{padding:12px 24px;margin:6px;border:1px solid #fbbf24;border-radius:8px;background:#131a2a;color:white;cursor:pointer}
button:hover{background:#fbbf24;color:black}
</style>
</head>
<body>

<h1>G0774 · Airport Tug</h1>
<p>Vehicle · Medium</p>

<div id="game">
<canvas id="c" width="960" height="540"></canvas>
</div>

<button onclick="startGame()">Start</button>
<button onclick="location.reload()">Restart</button>
<button onclick="showMenu()">Menu</button>

<script>
const canvas=document.getElementById("c");
const ctx=canvas.getContext("2d");

let started=false;

const aircraft=[
{x:270,y:440,size:"s",color:"#38bdf8"},
{x:680,y:440,size:"m",color:"#f472b6"},
{x:460,y:360,size:"l",color:"#a3e635"}
];

const SZ={
s:{name:"Small Jet",scale:.78},
m:{name:"Medium Jet",scale:1},
l:{name:"Cargo Plane",scale:1.24}
};

function drawPlane(a){
const z=SZ[a.size];

ctx.save();
ctx.translate(a.x,a.y);
ctx.scale(z.scale,z.scale);

// Shadow
ctx.fillStyle="#0007";
ctx.beginPath();
ctx.ellipse(6,9,52,11,0,0,Math.PI*2);
ctx.fill();

// Wings
ctx.fillStyle="#cbd5e1";
ctx.beginPath();
ctx.moveTo(6,-6);
ctx.lineTo(-14,-48);
ctx.lineTo(-27,-48);
ctx.lineTo(-12,-6);
ctx.moveTo(6,6);
ctx.lineTo(-14,48);
ctx.lineTo(-27,48);
ctx.lineTo(-12,6);

// Tail
ctx.moveTo(-38,-4);
ctx.lineTo(-48,-20);
ctx.lineTo(-54,-20);
ctx.lineTo(-46,-4);
ctx.moveTo(-38,4);
ctx.lineTo(-48,20);
ctx.lineTo(-54,20);
ctx.lineTo(-46,4);
ctx.fill();

// Cargo engines
if(a.size==="l"){
ctx.fillStyle="#475569";
ctx.fillRect(-10,-32,12,7);
ctx.fillRect(-10,25,12,7);
ctx.fillRect(-4,-18,14,7);
ctx.fillRect(-4,11,14,7);
}

// Aircraft body
ctx.fillStyle="#f1f5f9";
ctx.beginPath();
ctx.roundRect(-52,-8,100,16,8);
ctx.fill();

// Colour marking
ctx.fillStyle=a.color;
ctx.fillRect(-34,-3,60,6);

// Cockpit
ctx.fillStyle="#334155";
ctx.beginPath();
ctx.arc(40,0,4,0,Math.PI*2);
ctx.fill();

ctx.restore();
}

function drawAirport(){

ctx.fillStyle="#192238";
ctx.fillRect(0,0,960,540);

// Background grid
ctx.strokeStyle="#202a40";
ctx.lineWidth=1;

for(let x=0;x<960;x+=40){
ctx.beginPath();
ctx.moveTo(x,0);
ctx.lineTo(x,540);
ctx.stroke();
}

for(let y=0;y<540;y+=40){
ctx.beginPath();
ctx.moveTo(0,y);
ctx.lineTo(960,y);
ctx.stroke();
}

// Terminal
ctx.fillStyle="#080d18";
ctx.fillRect(0,0,960,150);

// Terminal lights
ctx.fillStyle="#fbbf24";
for(let x=20;x<960;x+=40){
ctx.fillRect(x,12,20,7);
}

// Gates
[180,630].forEach((x,i)=>{
ctx.strokeStyle=i===0?"#38bdf8":"#f472b6";
ctx.lineWidth=2;
ctx.strokeRect(x,30,170,95);

ctx.fillStyle="white";
ctx.font="bold 16px Arial";
ctx.textAlign="center";
ctx.fillText("GATE "+(i===0?"A":"B"),x+85,85);
});

// Taxi lane
ctx.fillStyle="#232c44";
ctx.fillRect(0,270,960,65);

ctx.strokeStyle="#fbbf24";
ctx.setLineDash([15,15]);
ctx.beginPath();
ctx.moveTo(0,302);
ctx.lineTo(960,302);
ctx.stroke();
ctx.setLineDash([]);

// Aircraft
aircraft.forEach(drawPlane);

// Airport tug
ctx.save();
ctx.translate(480,490);

ctx.fillStyle="#0007";
ctx.fillRect(-12,-3,32,20);

ctx.fillStyle="#fbbf24";
ctx.fillRect(-16,-10,32,20);

ctx.fillStyle="#1e293b";
ctx.fillRect(2,-7,8,14);

ctx.fillStyle="white";
ctx.fillRect(14,-8,3,4);
ctx.fillRect(14,4,3,4);

ctx.restore();

// Airport label
ctx.fillStyle="white";
ctx.font="bold 24px Arial";
ctx.textAlign="center";
ctx.fillText("AIRPORT APRON",480,205);

if(!started){
ctx.font="16px Arial";
ctx.fillStyle="#fbbf24";
ctx.fillText("Press START to begin",480,235);
}

}

function startGame(){
started=true;
drawAirport();
}

function showMenu(){
started=false;
drawAirport();
}

drawAirport();
</script>
</body>
</html>
"""

class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        data=HTML.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self,*args):
        pass

def main():
    http.server.ThreadingHTTPServer.allow_reuse_address=True

    for port in range(8774,8790):
        try:
            server=http.server.ThreadingHTTPServer(
                ("127.0.0.1",port),Handler)
            break
        except OSError:
            continue
    else:
        raise SystemExit("No free port found.")

    url=f"http://127.0.0.1:{port}"
    print(f"Airport Tug running at {url}")

    threading.Timer(0.6,lambda:webbrowser.open(url)).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nAirport Tug stopped.")

if __name__=="__main__":
    main()
