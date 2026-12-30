import json,sys,subprocess,http.server,threading,functools
from playwright.sync_api import sync_playwright
spec=json.load(open(sys.argv[1]));words=json.load(open('words.json'));mode=sys.argv[2]
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*a):pass
s=http.server.ThreadingHTTPServer(('127.0.0.1',8820),functools.partial(Q,directory='.'));threading.Thread(target=s.serve_forever,daemon=True).start()
with sync_playwright() as p:
  b=p.chromium.launch();pg=b.new_page(viewport={'width':1080,'height':1920})
  pg.goto('http://127.0.0.1:8820/template.html');pg.evaluate('([s,w])=>setup(s,w)',[spec,words]);pg.evaluate('document.fonts.ready');pg.wait_for_timeout(800)
  if mode=='stills':
    for t in [1.8,12.0,27.6,33.6,39.5,44.0]:
      pg.evaluate(f'render({t})');pg.screenshot(path=f'still_{t}.jpg',type='jpeg',quality=80)
  else:
    fps=30;n=int(spec['duration']*fps);out=sys.argv[3]
    ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate',str(fps),'-i','-','-i','vo.mp3','-filter_complex','[1:a]adelay=250|250,apad[a]','-map','0:v','-map','[a]','-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    for i in range(n):
      t=i/fps-0.25
      pg.evaluate(f'render({max(t,0)})');ff.stdin.write(pg.screenshot(type='jpeg',quality=88))
      if i%300==0:print('frame',i,'/',n,flush=True)
    ff.stdin.close();ff.wait()
  b.close()
s.shutdown()
