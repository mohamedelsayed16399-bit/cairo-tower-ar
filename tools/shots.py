import sys, pathlib, threading, http.server, functools, json
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parent.parent
tag=sys.argv[1] if len(sys.argv)>1 else 'after'
errs=[]
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
handler=functools.partial(Q, directory=str(root))
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),handler)
threading.Thread(target=srv.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{srv.server_address[1]}/index.html'
PLAY="""async (n)=>{const sleep=ms=>new Promise(r=>setTimeout(r,ms));
 for(let i=0;i<n;i++){for(let k=0;k<300;k++){const s=window.__t.st();
   if(!s.cur||s.over)break;
   if(Math.abs(s.cur.x-s.blocks[s.blocks.length-1].x)<9)break;
   await sleep(14)}
  window.__t.place();await sleep(110)}
 const s=window.__t.st();return{blocks:s.blocks.length,score:s.score,over:s.over,perfect:s.perfect}}"""
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/home/hatch/.cache/ms-playwright/chromium-1260/chrome-linux64/chrome',args=['--no-sandbox'])
    pg=b.new_page(viewport={'width':390,'height':844},device_scale_factor=1,is_mobile=True,has_touch=True)
    pg.on('console',lambda m:errs.append(m.type+': '+m.text) if m.type=='error' else None)
    pg.on('pageerror',lambda e:errs.append('pageerror: '+str(e)))
    pg.goto(url,wait_until='domcontentloaded'); pg.wait_for_timeout(900)
    pg.screenshot(path=str(root/'screenshots'/f'{tag}-menu.png'))
    pg.click('#go'); print('early',pg.evaluate(PLAY,3)); pg.wait_for_timeout(350)
    pg.screenshot(path=str(root/'screenshots'/f'{tag}-early.png'))
    print('play',pg.evaluate(PLAY,6)); pg.wait_for_timeout(350)
    pg.screenshot(path=str(root/'screenshots'/f'{tag}-play.png'))
    # fps sample
    fps=pg.evaluate("""async()=>{let n=0;const t0=performance.now();
      await new Promise(r=>{function f(){n++;performance.now()-t0<2000?requestAnimationFrame(f):r()}requestAnimationFrame(f)});
      return Math.round(n/((performance.now()-t0)/1000))}""")
    print('fps(headless)',fps)
    # force game over: place when far misaligned repeatedly via tap timing
    pg.evaluate("()=>{const s=window.__t.st();s.cur.x=-600;window.__t.place()}")
    pg.wait_for_timeout(1400)
    pg.screenshot(path=str(root/'screenshots'/f'{tag}-over.png'))
    print('over-state',pg.evaluate("()=>{const s=window.__t.st();return{blocks:s.blocks.length,score:s.score,over:s.over}}"))
    print('save',pg.evaluate("localStorage.getItem('cairo_tower_v1')"))
    pg.click('#again'); pg.wait_for_timeout(300)
    print('restart',pg.evaluate("()=>{const s=window.__t.st();return{blocks:s.blocks.length,score:s.score,over:s.over}}"))
    pg.click('#slw'); pg.wait_for_timeout(200)
    print('slow-used',pg.evaluate("document.getElementById('sln').textContent"))
    pg.click('#snd'); pg.click('#snd')
    print('sound-toggle-save',pg.evaluate("localStorage.getItem('cairo_tower_v1')"))
    print('ERRORS',errs if errs else 'none')
    b.close()
