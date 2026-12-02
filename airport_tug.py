
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import threading
import webbrowser

HTML = r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>G0774 Airport Tug</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#101923;color:white;font-family:Arial,sans-serif;text-align:center}
h1{margin:14px 0 8px;color:#7dd3fc}
#hud{display:flex;justify-content:center;gap:12px;flex-wrap:wrap;margin:10px auto;max-width:960px}
.stat{background:#243444;padding:8px 13px;border-radius:8px;font-size:14px}
canvas{display:block;margin:10px auto;background:#263c45;border:3px solid #78909c;border-radius:10px;max-width:96vw}
button{padding:10px 17px;margin:5px;border:0;border-radius:7px;background:#0284c7;color:white;font-weight:bold;cursor:pointer}
button:hover{background:#0369a1}
#controls{margin:10px;color:#cbd5e1;font-size:13px}
#overlay{position:fixed;inset:0;background:#07111eeF;display:flex;align-items:center;justify-content:center;z-index:5}
.panel{background:#1e293b;border:2px solid #38bdf8;border-radius:14px;padding:25px;width:min(440px,92vw);box-shadow:0 10px 40px #0008}
.panel h2{color:#7dd3fc}
.panel p{line-height:1.5;color:#e2e8f0}
.hidden{display:none!important}
#message{height:22px;color:#facc15;font-weight:bold}
.bar{display:inline-block;width:100px;height:9px;background:#475569;border-radius:8px;overflow:hidden;vertical-align:middle}
.fill{height:100%;width:100%;background:#22c55e}
</style>
</head>
<body>
<h1>G0774 AIRPORT TUG</h1>

<div id="hud">
 <div class="stat">Level: <b id="level">1</b>/5</div>
 <div class="stat">Time: <b id="time">90</b>s</div>
 <div class="stat">Target: <b id="target">1</b></div>
 <div class="stat">Parked: <b id="parked">0</b></div>
 <div class="stat">Score: <b id="score">0</b></div>
 <div class="stat">Best: <b id="best">0</b></div>
 <div class="stat">Collisions: <b id="hits">0</b></div>
 <div class="stat">Hook: <b id="hook">OFF</b></div>
 <div class="stat">Fuel: <span class="bar"><span id="fuelFill" class="fill"></span></span></div>
 <div class="stat">Damage: <span class="bar"><span id="damageFill" class="fill"></span></span></div>
</div>

<canvas id="game" width="960" height="540"></canvas>
<div id="message">Ready for airport operations.</div>
<div>
 <button onclick="togglePause()">Pause / Resume (P)</button>
 <button onclick="toggleSound()">Sound: <span id="soundLabel">ON</span></button>
 <button onclick="restartGame()">Restart</button>
</div>
<div id="controls">
Move: W A S D / Arrow Keys | Hook: H | Attach / Park: E |
Brake: Space | Pause: P | Refill: R | Repair: M
</div>

<div id="overlay">
 <div class="panel" id="menuPanel">
  <h2>G0774 Airport Tug</h2>
  <p>Drive the airport tug, connect aircraft and move them safely into the parking zones.</p>
  <p>Your best score will be saved in this browser.</p>
  <h3>Best Score: <span id="menuBest">0</span></h3>
  <button onclick="startGame()">Play Game</button>
  <button onclick="showInstructions()">Instructions</button>
 </div>
 <div class="panel hidden" id="instructionPanel">
  <h2>How to Play</h2>
  <p>1. Drive near an aircraft.</p>
  <p>2. Press H to activate the hook.</p>
  <p>3. Press E to attach the aircraft.</p>
  <p>4. Drive into a marked parking zone and press E to park.</p>
  <p>5. Refill fuel at the fuel station and repair damage at the repair station.</p>
  <button onclick="showMenu()">Back</button>
 </div>
 <div class="panel hidden" id="pausePanel">
  <h2>Game Paused</h2>
  <p>Your mission is waiting.</p>
  <button onclick="togglePause()">Resume</button>
  <button onclick="restartGame()">Restart</button>
  <button onclick="showMenu()">Main Menu</button>
 </div>
 <div class="panel hidden" id="endPanel">
  <h2 id="endTitle">Mission Complete!</h2>
  <p id="endText"></p>
  <h3>Final Score: <span id="finalScore">0</span></h3>
  <h3>Best Score: <span id="finalBest">0</span></h3>
  <h2 id="rating"></h2>
  <button onclick="restartGame()">Play Again</button>
  <button onclick="showMenu()">Main Menu</button>
 </div>
</div>

<script>
const canvas=document.getElementById("game");
const ctx=canvas.getContext("2d");

const levelTargets=[1,1,2,2,3];
const levelTimes=[90,100,110,120,130];

let level=1, parked=0, score=0, timeLeft=90;
let hits=0, fuel=100, damage=0;
let running=false, paused=false, gameOver=false, gameCompleted=false;
let hookActive=false, attachedPlane=null;
let soundOn=true, lastCollision=0;
let keys={};

function loadBestScore(){
 try{
  return Math.max(0,parseInt(localStorage.getItem("g0774AirportTugBest")||"0",10)||0);
 }catch(error){return 0;}
}
let highScore=loadBestScore();

function saveBestScore(){
 if(score>highScore){
  highScore=score;
  try{localStorage.setItem("g0774AirportTugBest",String(highScore));}
  catch(error){}
 }
 updateHUD();
}

const tug={x:450,y:300,angle:0,speed:0,maxSpeed:3.2};
let planes=[];
let traffic=[];

function makePlanes(){
 const positions=[[220,170],[700,170],[220,380]];
 planes=positions.map((p,i)=>({
  x:p[0],y:p[1],angle:0,color:["#f8fafc","#fbbf24","#fca5a5"][i],
  parked:false,id:i
 }));
}

function makeTraffic(){
 traffic=[
  {x:80,y:260,vx:1.2,color:"#f97316"},
  {x:850,y:310,vx:-1.4,color:"#a78bfa"},
  {x:480,y:90,vx:1.0,color:"#34d399"}
 ];
}

function resetGame(){
 level=1;parked=0;score=0;timeLeft=levelTimes[0];
 hits=0;fuel=100;damage=0;hookActive=false;attachedPlane=null;
 tug.x=450;tug.y=300;tug.angle=0;tug.speed=0;
 gameOver=false;gameCompleted=false;paused=false;
 makePlanes();makeTraffic();updateHUD();
}

function startGame(){
 resetGame();
 running=true;
 hideAllPanels();
 document.getElementById("overlay").classList.add("hidden");
 message("Mission started. Move towards an aircraft.");
}

function restartGame(){startGame();}

function showMenu(){
 running=false;paused=false;
 hideAllPanels();
 document.getElementById("menuPanel").classList.remove("hidden");
 document.getElementById("overlay").classList.remove("hidden");
 document.getElementById("menuBest").textContent=highScore;
}

function showInstructions(){
 hideAllPanels();
 document.getElementById("instructionPanel").classList.remove("hidden");
 document.getElementById("overlay").classList.remove("hidden");
}

function hideAllPanels(){
 ["menuPanel","instructionPanel","pausePanel","endPanel"].forEach(id=>
  document.getElementById(id).classList.add("hidden"));
}

function togglePause(){
 if(!running||gameOver||gameCompleted)return;
 paused=!paused;
 if(paused){
  hideAllPanels();
  document.getElementById("pausePanel").classList.remove("hidden");
  document.getElementById("overlay").classList.remove("hidden");
 }else{
  document.getElementById("overlay").classList.add("hidden");
  message("Mission resumed.");
 }
}

function message(text){
 document.getElementById("message").textContent=text;
}

function playSound(frequency=440,duration=0.12){
 if(!soundOn)return;
 try{
  const AudioContext=window.AudioContext||window.webkitAudioContext;
  const audio=new AudioContext();
  const oscillator=audio.createOscillator();
  const gain=audio.createGain();
  oscillator.frequency.value=frequency;
  gain.gain.value=0.06;
  oscillator.connect(gain);gain.connect(audio.destination);
  oscillator.start();gain.gain.exponentialRampToValueAtTime(0.001,audio.currentTime+duration);
  oscillator.stop(audio.currentTime+duration);
  oscillator.onended=()=>audio.close();
 }catch(error){}
}

function toggleSound(){
 soundOn=!soundOn;
 document.getElementById("soundLabel").textContent=soundOn?"ON":"OFF";
}

function distance(a,b){return Math.hypot(a.x-b.x,a.y-b.y);}

function toggleHook(){
 hookActive=!hookActive;
 message(hookActive?"Tow hook activated.":"Tow hook deactivated.");
 playSound(500);
}

function toggleAircraftAttachment(){
 if(!hookActive){
  message("Activate the hook first with H.");
  return;
 }
 if(attachedPlane){
  tryParkAircraft();
  return;
 }
 const available=planes.filter(p=>!p.parked);
 let nearest=null,best=Infinity;
 available.forEach(p=>{
  const d=distance(tug,p);
  if(d<best){best=d;nearest=p;}
 });
 if(nearest&&best<75){
  attachedPlane=nearest;
  message("Aircraft connected. Drive to a parking zone.");
  playSound(650);
 }else{
  message("Move closer to an aircraft.");
 }
}

function tryParkAircraft(){
 const zones=[{x:820,y:155},{x:820,y:420}];
 const zone=zones.find(z=>Math.hypot(tug.x-z.x,tug.y-z.y)<75);
 if(zone&&attachedPlane){
  attachedPlane.parked=true;
  attachedPlane.x=zone.x;
  attachedPlane.y=zone.y;
  parked++;
  score+=100;
  attachedPlane=null;
  message("Aircraft parked! +100 points.");
  playSound(850);
  checkLevelProgress();
 }else{
  attachedPlane=null;
  message("Aircraft detached. Move into a parking zone before detaching to park.");
  playSound(350);
 }
}

function checkLevelProgress(){
 if(parked>=levelTargets[level-1]){
  const bonus=Math.max(0,Math.floor(timeLeft*2));
  score+=bonus;
  if(level===5){
   finishGame(true);
  }else{
   level++;
   parked=0;
   timeLeft=levelTimes[level-1];
   attachedPlane=null;
   makePlanes();
   message("Level "+level+" started! Time bonus: "+bonus);
   playSound(900);
  }
 }
}

function finishGame(won){
 if(gameOver||gameCompleted)return;
 gameCompleted=won;
 gameOver=!won;
 running=false;
 saveBestScore();
 const rating=score>=1400?"GOLD":score>=900?"SILVER":"BRONZE";
 document.getElementById("endTitle").textContent=won?"Mission Completed!":"Time Over!";
 document.getElementById("endText").textContent=won?
  "Excellent work! You completed all five airport levels.":
  "The mission timer reached zero. Try again to improve your score.";
 document.getElementById("finalScore").textContent=score;
 document.getElementById("finalBest").textContent=highScore;
 document.getElementById("rating").textContent="RATING: "+rating;
 hideAllPanels();
 document.getElementById("endPanel").classList.remove("hidden");
 document.getElementById("overlay").classList.remove("hidden");
 message(won?"All missions completed!":"Mission failed.");
 playSound(won?1000:180,0.3);
}

function refillFuel(){
 if(Math.hypot(tug.x-480,tug.y-465)<65){
  fuel=100;message("Fuel refilled.");
  playSound(700);
 }else message("Move near the fuel station to refill.");
}

function repairTug(){
 if(Math.hypot(tug.x-730,tug.y-465)<65){
  damage=0;message("Tug repaired. Damage cleared.");
  playSound(750);
 }else message("Move near the repair station to repair.");
}

function handleInput(){
 if(!running||paused||gameOver||gameCompleted)return;
 if(keys["h"]){toggleHook();keys["h"]=false;}
 if(keys["e"]){toggleAircraftAttachment();keys["e"]=false;}
 if(keys["r"]){refillFuel();keys["r"]=false;}
 if(keys["m"]){repairTug();keys["m"]=false;}

 const forward=keys["w"]||keys["arrowup"];
 const reverse=keys["s"]||keys["arrowdown"];
 const left=keys["a"]||keys["arrowleft"];
 const right=keys["d"]||keys["arrowright"];
 const braking=keys[" "];

 if(fuel>0){
  if(forward)tug.speed+=0.08;
  if(reverse)tug.speed-=0.07;
 }else{
  tug.speed*=0.96;
 }
 if(braking)tug.speed*=0.82;

 // Critical damage now slows the tug but does not completely trap it.
 const damagedMax=damage>=80?0.8:tug.maxSpeed;
 const maxSpeed=attachedPlane?Math.min(damagedMax,1.7):damagedMax;
 tug.speed=Math.max(-maxSpeed*0.55,Math.min(maxSpeed,tug.speed));

 if(Math.abs(tug.speed)>0.08){
  const steering=0.045*(tug.speed>0?1:-1);
  if(left)tug.angle-=steering;
  if(right)tug.angle+=steering;
 }
 tug.x+=Math.cos(tug.angle)*tug.speed;
 tug.y+=Math.sin(tug.angle)*tug.speed;
 tug.x=Math.max(25,Math.min(935,tug.x));
 tug.y=Math.max(25,Math.min(515,tug.y));

 if(Math.abs(tug.speed)>0.15){
  fuel=Math.max(0,fuel-0.012);
 }
}

function updateAttachedPlane(){
 if(!attachedPlane)return;
 attachedPlane.x=tug.x-Math.cos(tug.angle)*55;
 attachedPlane.y=tug.y-Math.sin(tug.angle)*55;
 attachedPlane.angle=tug.angle;
}

function updateTraffic(){
 traffic.forEach(v=>{
  v.x+=v.vx;
  if(v.x<25||v.x>935)v.vx*=-1;
 });
}

function checkCollisions(){
 const now=Date.now();
 traffic.forEach(v=>{
  if(Math.hypot(tug.x-v.x,tug.y-v.y)<29&&now-lastCollision>1200){
   lastCollision=now;
   hits++;
   timeLeft=Math.max(0,timeLeft-5);
   score=Math.max(0,score-25);
   damage=Math.min(100,damage+20);
   tug.speed*=-0.45;
   message("Collision! -5 seconds, -25 points, +20 damage.");
   playSound(150,0.2);
  }
 });
}

function update(){
 if(!running||paused||gameOver||gameCompleted)return;
 handleInput();
 updateAttachedPlane();
 updateTraffic();
 checkCollisions();
 if(timeLeft<=0){finishGame(false);return;}
 if(damage>=80)message("CRITICAL DAMAGE! Drive slowly to the repair station.");
 updateHUD();
}

function updateHUD(){
 document.getElementById("level").textContent=level;
 document.getElementById("time").textContent=Math.ceil(timeLeft);
 document.getElementById("target").textContent=levelTargets[level-1]||3;
 document.getElementById("parked").textContent=parked;
 document.getElementById("score").textContent=score;
 document.getElementById("best").textContent=highScore;
 document.getElementById("hits").textContent=hits;
 document.getElementById("hook").textContent=hookActive?"ON":"OFF";
 document.getElementById("fuelFill").style.width=fuel+"%";
 document.getElementById("damageFill").style.width=damage+"%";
 document.getElementById("fuelFill").style.background=fuel<25?"#ef4444":"#22c55e";
 document.getElementById("damageFill").style.background=damage>=60?"#ef4444":"#22c55e";
 document.getElementById("menuBest").textContent=highScore;
}

function drawPlane(p){
 ctx.save();
 ctx.translate(p.x,p.y);
 ctx.rotate(p.angle);
 ctx.fillStyle=p.color;
 ctx.fillRect(-25,-8,50,16);
 ctx.fillRect(-8,-25,16,50);
 ctx.fillStyle="#334155";
 ctx.fillRect(17,-5,13,10);
 ctx.restore();
}

function drawTug(){
 ctx.save();
 ctx.translate(tug.x,tug.y);
 ctx.rotate(tug.angle);
 ctx.fillStyle=damage>=60?"#dc2626":"#facc15";
 ctx.fillRect(-19,-12,38,24);
 ctx.fillStyle="#0f172a";
 ctx.fillRect(-7,-9,14,18);
 ctx.fillStyle="#111827";
 ctx.fillRect(-13,-16,9,5);
 ctx.fillRect(5,-16,9,5);
 ctx.fillRect(-13,11,9,5);
 ctx.fillRect(5,11,9,5);
 ctx.strokeStyle=hookActive?"#22c55e":"#e2e8f0";
 ctx.lineWidth=3;
 ctx.beginPath();ctx.moveTo(-20,0);ctx.lineTo(-30,0);ctx.stroke();
 ctx.restore();
}

function drawScene(){
 ctx.clearRect(0,0,960,540);
 ctx.fillStyle="#526b60";ctx.fillRect(0,0,960,540);

 // Terminal building
 ctx.fillStyle="#64748b";ctx.fillRect(0,0,960,65);
 ctx.fillStyle="#cbd5e1";ctx.fillRect(20,15,920,35);
 ctx.fillStyle="#334155";ctx.font="18px Arial";
 ctx.fillText("AIRPORT TERMINAL",390,40);

 // Taxi lanes
 ctx.fillStyle="#374151";ctx.fillRect(0,220,960,100);
 ctx.fillRect(400,65,100,475);
 ctx.strokeStyle="#f8fafc";ctx.setLineDash([18,14]);ctx.lineWidth=3;
 ctx.beginPath();ctx.moveTo(0,270);ctx.lineTo(960,270);
 ctx.moveTo(450,65);ctx.lineTo(450,540);ctx.stroke();ctx.setLineDash([]);

 // Parking zones
 [{x:820,y:155},{x:820,y:420}].forEach((z,i)=>{
  ctx.strokeStyle="#22c55e";ctx.lineWidth=4;
  ctx.strokeRect(z.x-45,z.y-35,90,70);
  ctx.fillStyle="#dcfce7";ctx.font="13px Arial";
  ctx.fillText("GATE "+(i+1),z.x-25,z.y+5);
 });

 // Fuel station
 ctx.fillStyle="#0ea5e9";ctx.fillRect(450,440,60,45);
 ctx.fillStyle="white";ctx.font="12px Arial";
 ctx.fillText("FUEL",462,467);

 // Repair station
 ctx.fillStyle="#a855f7";ctx.fillRect(700,440,60,45);
 ctx.fillStyle="white";ctx.fillText("REPAIR",706,467);

 planes.forEach(p=>{if(!p.parked)drawPlane(p);});
 planes.filter(p=>p.parked).forEach(drawPlane);

 traffic.forEach(v=>{
  ctx.fillStyle=v.color;ctx.fillRect(v.x-14,v.y-9,28,18);
  ctx.fillStyle="#111827";ctx.fillRect(v.x-8,v.y-12,10,4);
  ctx.fillRect(v.x+4,v.y+8,8,4);
 });

 if(attachedPlane){
  ctx.strokeStyle="#facc15";ctx.lineWidth=3;
  ctx.beginPath();ctx.moveTo(tug.x,tug.y);
  ctx.lineTo(attachedPlane.x,attachedPlane.y);ctx.stroke();
 }
 drawTug();

 ctx.fillStyle="white";ctx.font="14px Arial";
 ctx.fillText("AIRPORT APRON",15,515);
}

function gameLoop(){
 update();
 drawScene();
 requestAnimationFrame(gameLoop);
}

document.addEventListener("keydown",e=>{
 const key=e.key.toLowerCase();
 if(["arrowup","arrowdown","arrowleft","arrowright"," "].includes(key))e.preventDefault();
 if(key==="p"){togglePause();return;}
 keys[key]=true;
});
document.addEventListener("keyup",e=>{keys[e.key.toLowerCase()]=false;});

canvas.addEventListener("click",e=>{
 if(!running||paused)return;
 const rect=canvas.getBoundingClientRect();
 const x=(e.clientX-rect.left)*(canvas.width/rect.width);
 const y=(e.clientY-rect.top)*(canvas.height/rect.height);
 if(x>450&&x<510&&y>440&&y<485)refillFuel();
 if(x>700&&x<760&&y>440&&y<485)repairTug();
});

setInterval(()=>{
 if(running&&!paused&&!gameOver&&!gameCompleted){
  timeLeft=Math.max(0,timeLeft-1);
  if(timeLeft<=0)finishGame(false);
  updateHUD();
 }
},1000);

makePlanes();
makeTraffic();
updateHUD();
gameLoop();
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


def start_server():
    for port in range(8774, 8790):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            print(f"G0774 Airport Tug is running at http://127.0.0.1:{port}")
            threading.Timer(1, lambda: webbrowser.open(
                f"http://127.0.0.1:{port}"
            )).start()
            server.serve_forever()
            return
        except OSError:
            continue

    print("Could not find an available port between 8774 and 8789.")


if __name__ == "__main__":
    start_server()
