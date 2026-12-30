import json,sys,subprocess,http.server,threading,functools,re,os
from playwright.sync_api import sync_playwright
spec=json.load(open(sys.argv[1]));mode=sys.argv[2]
W=json.load(open(spec['words']))
norm=lambda x:re.sub(r'[^a-z0-9]','',x.lower())
def find(ph,after=0):
  toks=[norm(x) for x in ph.split()];
  for i in range(after,len(W)-len(toks)+1):
    if all(norm(W[i+j][0]).startswith(toks[j]) for j in range(len(toks))): return i,i+len(toks)-1
  raise SystemExit('anchor not found: '+ph)
for k,(ph1,ph2) in enumerate(spec.get('cuts',[])):
  a1,_=find(ph1); _,b2=find(ph2,a1)
  t0=(W[a1-1][2]+W[a1][1])/2 if a1>0 else 0; t1=(W[b2][2]+W[b2+1][1])/2 if b2+1<len(W) else W[b2][2]
  src=spec['audio']; out=f"cut_{spec['id']}_{k}.mp3"
  subprocess.run(['ffmpeg','-y','-loglevel','error','-i',src,'-filter_complex',f"[0:a]atrim=0:{t0},asetpts=PTS-STARTPTS[a];[0:a]atrim={t1},asetpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=0:a=1[o]",'-map','[o]','-b:a','192k',out],check=True)
  sh=t1-t0; W=W[:a1]+[[w[0],w[1]-sh,w[2]-sh] for w in W[b2+1:]]; spec['audio']=out
cut=spec.get('cutAfter')
if cut: a,b=find(cut); W=W[:b+1]
last=W[-1][2]
pos=0;sc=spec['scenes']
for s in sc:
  if s['type']=='end': continue
  i,_=find(s['start'],pos); pos=i; s['start']=max(0,W[i][1]-0.12) if s is not sc[0] else 0
  for key in ('items','lines','rows'):
    for it in s.get(key,[]): it['at']=W[find(it['at'],pos)[0]][1]
  for key in ('at','preAt'):
    if isinstance(s.get(key),str): s[key]=W[find(s[key],pos)[0]][1]
  if isinstance(s.get('count'),str): a,b=find(s['count'],pos); s['countFrom']=W[a][1]; s['countTo']=W[b][2]
for k,s in enumerate(sc):
  if s['type']=='end': s['start']=last+0.45; s['end']=last+3.0
  else: s['end']=sc[k+1]['start'] if sc[k+1]['type']!='end' else last+0.45
spec['duration']=last+3.0
for s in sc:
  for key in ('items','lines','rows'):
    for it in s.get(key,[]):
      it['at']=it['at'] if isinstance(it['at'],(int,float)) else 0
class Q(http.server.SimpleHTTPRequestHandler):
  def log_message(self,*a):pass
port=8830+os.getpid()%50
srv=http.server.ThreadingHTTPServer(('127.0.0.1',port),functools.partial(Q,directory='.'));threading.Thread(target=srv.serve_forever,daemon=True).start()
with sync_playwright() as p:
  b=p.chromium.launch();pg=b.new_page(viewport={'width':1080,'height':1920})
  pg.goto(f'http://127.0.0.1:{port}/template.html');pg.evaluate('([s,w])=>setup(s,w)',[spec,W]);pg.evaluate('document.fonts.ready');pg.wait_for_timeout(800)
  if spec.get('dec') is not None: pg.evaluate(f"window._dec={spec['dec']}")
  if mode=='cover':
    pg.add_style_tag(content='.cap,.top,.prog{display:none!important}')
    pg.evaluate(f'render({min(sc[0]["end"]-0.3,sc[0]["start"]+2.4)})');pg.screenshot(path=sys.argv[3],type='jpeg',quality=85)
  elif mode=='stills':
    ts=[ (s['start']+s['end'])/2+0.6 for s in sc]
    for k,t in enumerate(ts):
      pg.evaluate(f'render({t})');pg.screenshot(path=f"st_{spec['id']}_{k}.jpg",type='jpeg',quality=78)
  else:
    fps=30;n=int(spec['duration']*fps);out=sys.argv[3]
    af=f"[1:a]atrim=0:{last+0.5},afade=t=out:st={last+0.2}:d=0.3,adelay=250|250,apad[a]"
    ff=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-framerate',str(fps),'-i','-','-i',spec['audio'],'-filter_complex',af,'-map','0:v','-map','[a]','-c:v','libx264','-preset','veryfast','-crf','21','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-shortest','-movflags','+faststart',out],stdin=subprocess.PIPE)
    for i in range(n):
      t=max(i/fps-0.25,0); pg.evaluate(f'render({t})'); ff.stdin.write(pg.screenshot(type='jpeg',quality=88))
    ff.stdin.close();ff.wait()
  b.close()
srv.shutdown()
print('ok',spec['id'],round(spec['duration'],1))
