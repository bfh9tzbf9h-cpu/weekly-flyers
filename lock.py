"""Puts the published flyer behind a login.

The flyer is encrypted with a key made from the username and password, so the
published file can't be read without them. The password is the FLYER_PASSWORD secret.
"""
import base64
import os
from pathlib import Path

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

USERNAME = "admin"
ROUNDS = 600_000

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex"><title>Popcorn Mainframe</title><style>
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#000;color:#3f6;font:15px "Courier New",monospace}
canvas{position:fixed;inset:0;width:100%;height:100%;opacity:.55}
form{position:relative;display:flex;flex-direction:column;gap:10px;width:min(340px,84vw);padding:18px;background:#001204ee;border:2px solid #3f6;border-radius:8px;box-shadow:0 0 30px #3f68}
h1{margin:0;font-size:21px;text-align:center;text-shadow:0 0 8px #3f6}p{margin:0;line-height:1.4}
input,button{font:inherit;font-size:16px;padding:11px;border-radius:4px;border:1px solid #3f6}
input{background:#000;color:#3f6}input::placeholder{color:#2a9a48}button{background:#3f6;color:#001204;font-weight:700;cursor:pointer}
#m{min-height:2.8em;text-align:center}.bad{color:#ff5a5a}
.warn{font-size:12px;text-align:center;color:#ffd84d}</style></head><body>
<canvas id="rain" aria-hidden="true"></canvas>
<form id="f"><h1>🍿 POPCORN MAINFRAME 🍿</h1>
<p>&gt; TOP SECRET: this week's film times<br>&gt; Firewall: 1 usher with a torch<br>&gt; Snack defences: MAXIMUM</p>
<input id="u" placeholder="Agent name" aria-label="Username" autocomplete="username" autocapitalize="none" required>
<input id="p" type="password" placeholder="Secret code" aria-label="Password" autocomplete="current-password" required>
<button>HACK THE FLYER</button><div id="m" role="status"></div>
<div class="warn">⚠ Intruders will be made to sit behind a very tall man</div></form>
<script>
(()=>{
const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
const canvas=document.getElementById('rain'), x=canvas.getContext('2d'), chars=['0','1','🍿','🎬','0','1','🎟'];
let drops=[];
const size=()=>{ canvas.width=innerWidth; canvas.height=innerHeight; drops=Array.from({length:Math.ceil(innerWidth/18)},()=>Math.random()*-40); };
const rain=()=>{
  x.fillStyle='rgba(0,0,0,.12)'; x.fillRect(0,0,canvas.width,canvas.height);
  x.fillStyle='#3f6'; x.font='15px monospace';
  drops.forEach((y,i)=>{ x.fillText(chars[Math.random()*chars.length|0],i*18,y*18); drops[i]=y*18>canvas.height&&Math.random()>.97?0:y+1; });
};
size(); addEventListener('resize',size);
const still=matchMedia('(prefers-reduced-motion: reduce)').matches;
if(still) for(let i=0;i<60;i++) rain();
const timer=still?0:setInterval(rain,60);
document.getElementById('f').onsubmit=async e=>{
  e.preventDefault();
  const m=document.getElementById('m'); m.className=''; m.textContent='Bypassing the popcorn machine...';
  try{
    const who=document.getElementById('u').value.trim().toLowerCase()+':'+document.getElementById('p').value;
    const base=await crypto.subtle.importKey('raw',new TextEncoder().encode(who),'PBKDF2',false,['deriveKey']);
    const key=await crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt:bytes('__SALT__'),iterations:__ROUNDS__},base,{name:'AES-GCM',length:256},false,['decrypt']);
    const clear=await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes('__IV__')},key,bytes('__DATA__'));
    m.textContent='ACCESS GRANTED. Enjoy the show.';
    await new Promise(done=>setTimeout(done,700));
    clearInterval(timer);
    document.open(); document.write(new TextDecoder().decode(clear)); document.close();
  }catch(err){ m.className='bad'; m.textContent='ACCESS DENIED. Wrong username or password.'; }
};
})();
</script></body></html>"""


def locked(html, password):
    salt, iv = os.urandom(16), os.urandom(12)
    key = PBKDF2HMAC(hashes.SHA256(), 32, salt, ROUNDS).derive(f"{USERNAME}:{password}".encode())
    data = AESGCM(key).encrypt(iv, html.encode(), None)
    page = PAGE.replace("__ROUNDS__", str(ROUNDS))
    for name, value in (("__SALT__", salt), ("__IV__", iv), ("__DATA__", data)):
        page = page.replace(name, base64.b64encode(value).decode())
    return page


def lock_output(folder: Path, password):
    """Leaves only the login page: no readable flyer or PDF is published."""
    page = locked((folder / "latest.html").read_text(), password)
    for old in [*folder.glob("*.pdf"), *folder.glob("*.html")]:
        old.unlink()
    (folder / "latest.html").write_text(page)
    (folder / "index.html").write_text(page)
