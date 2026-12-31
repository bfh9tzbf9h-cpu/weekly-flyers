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
<meta name="robots" content="noindex"><title>Flyer login</title><style>
body{margin:0;min-height:100vh;display:flex;align-items:center;justify-content:center;background:#2a0b13;color:#fff;font:16px Arial,sans-serif}
form{display:flex;flex-direction:column;gap:12px;width:min(280px,85vw)}input,button{font:inherit;padding:11px;border:0;border-radius:6px}
button{background:#f1eda6;color:#4a1520;font-weight:700}</style></head><body>
<form id="f"><h1>Station Cinema flyer</h1>
<input id="u" placeholder="Username" aria-label="Username" autocomplete="username" autocapitalize="none" required>
<input id="p" type="password" placeholder="Password" aria-label="Password" autocomplete="current-password" required>
<button>Log in</button><div id="m" role="alert"></div></form>
<script>
(()=>{
const bytes=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
document.getElementById('f').onsubmit=async e=>{
  e.preventDefault();
  const m=document.getElementById('m'); m.textContent='Checking...';
  try{
    const who=document.getElementById('u').value.trim().toLowerCase()+':'+document.getElementById('p').value;
    const base=await crypto.subtle.importKey('raw',new TextEncoder().encode(who),'PBKDF2',false,['deriveKey']);
    const key=await crypto.subtle.deriveKey({name:'PBKDF2',hash:'SHA-256',salt:bytes('__SALT__'),iterations:__ROUNDS__},base,{name:'AES-GCM',length:256},false,['decrypt']);
    const clear=await crypto.subtle.decrypt({name:'AES-GCM',iv:bytes('__IV__')},key,bytes('__DATA__'));
    document.open(); document.write(new TextDecoder().decode(clear)); document.close();
  }catch(err){ m.textContent='Wrong username or password.'; }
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
