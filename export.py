import re, json, html as H

man = {l.split()[0].rsplit('.', 1)[0]: l.split()[1] for l in open('/home/claude/wm/manifest.txt') if l.strip()}
import subprocess
_src_txt=open('/home/claude/wm/src/Main.dc.html').read()
_js=_src_txt.split('data-dc-script')[1]
_js=_js[_js.index('class Component'):_js.index('</script>')]
open('/tmp/data.js','w').write('class DCLogic{constructor(p){this.props=p||{}} setState(){}}\n'+_js+'\nconst c=new Component({});const v=c.renderVals();delete v.onMove;console.log(JSON.stringify(v));')
open('/tmp/vals.json','w').write(subprocess.check_output(['node','/tmp/data.js']).decode())
vals = json.load(open('/tmp/vals.json'))
import sys; sys.path.insert(0,'/home/claude/wm')
from content_lib import load_posts, href as post_href
vals['insights'] = [dict(title=p['title'], category=p['category'], read=p['read'], image=p['image'], href=post_href(p, 'insights/')) for p in load_posts()[:3]]


import base64, os.path
def _src(k):
    if k=='logo': return 'assets/logo.png'
    p='/home/claude/wm/logos/%s.png' % k[5:] if k.startswith('logo_') else None
    if p and os.path.exists(p):
        return 'data:image/png;base64,' + base64.b64encode(open(p,'rb').read()).decode()
    return man[k]
def img(s):
    return re.sub(r'IMG:([a-z_]+)', lambda m: _src(m.group(1)), s)


def lookup(path, ctx):
    path = path.strip()
    if path in ('true', 'false'):
        return path == 'true'
    cur = ctx
    for p in path.split('.'):
        if isinstance(cur, dict) and p in cur:
            cur = cur[p]
        else:
            return ''
    return cur


def find_close(s, start, tag):
    depth = 0
    i = start
    pat = re.compile(r'<(/?)' + tag + r'\b')
    while True:
        m = pat.search(s, i)
        if m.group(1) == '':
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                end = s.index('>', m.start()) + 1
                return m.start(), end
        i = m.end()


def render(s, ctx):
    out = ''
    i = 0
    while True:
        m = re.search(r'<sc-(for|if)\b([^>]*)>', s[i:])
        if not m:
            out += holes(s[i:], ctx)
            return out
        a = i + m.start()
        out += holes(s[i:a], ctx)
        tag = 'sc-' + m.group(1)
        cs, ce = find_close(s, a, tag)
        body = s[i + m.end():cs]
        attrs = m.group(2)
        if tag == 'sc-for':
            lst = lookup(re.search(r'list="\{\{(.*?)\}\}"', attrs).group(1), ctx)
            name = re.search(r'as="(\w+)"', attrs).group(1)
            for idx, it in enumerate(lst):
                c2 = dict(ctx); c2[name] = it; c2['$index'] = idx
                out += render(body, c2)
        else:
            v = lookup(re.search(r'value="\{\{(.*?)\}\}"', attrs).group(1), ctx)
            if v:
                out += render(body, ctx)
        i = ce


def holes(s, ctx):
    def r(m):
        v = lookup(m.group(1), ctx)
        return H.escape(str(v), quote=True) if not isinstance(v, bool) else ''
    return re.sub(r'\{\{(.*?)\}\}', r, s)


def convert(path, title, desc, extra_js='', hero='hero_lens.html'):
    src = open(path).read()
    helmet = src[src.index('<helmet>') + 8:src.index('</helmet>')]
    body = src[src.index('</helmet>') + 9:src.index('</x-dc>')]
    ctx = dict(vals); ctx['mx'] = 700; ctx['my'] = 400
    body = render(body, ctx)
    if 'id="top"' in body:
        a=body.index('<section id="top"'); b=body.index('</section>',a)+10
        body=body[:a]+open('/home/claude/wm/src/'+hero).read()+body[b:]
    import os
    if 'id="contact"' in body:
        a=body.index('<section id="contact"'); b=body.index('</section>',a)+10
        body=body[:a]+open('/home/claude/wm/src/contact_form.html').read()+body[b:]
    if os.environ.get('FILTER')=='b' and 'id="filter"' in body:
        a=body.index('<section id="filter"'); b=body.index('</section>',a)+10
        body=body[:a]+open('/home/claude/wm/src/filter_b.html').read()+body[b:]
    body = body.replace('onMouseMove="700"', 'id="hero"').replace('onMouseMove=""', 'id="hero"')
    body = body.replace('radial-gradient(520px circle at 700px 400px', 'radial-gradient(520px circle at var(--mx,70%) var(--my,40%)')
    body = re.sub(r'href="([\w-]+)\.dc\.html"', lambda m: 'href="%s.html"' % ('index' if m.group(1) == 'Main' else m.group(1).lower()), body)
    out = ('<!doctype html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
           '<title>%s</title>\n<meta name="description" content="%s">\n<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">\n<meta property="og:type" content="website"><meta property="og:site_name" content="Worthmont"><meta property="og:title" content="Worthmont | See Dubai clearly"><meta property="og:description" content="Dubai real estate advisory for international investors. Strategy first. Property second."><meta property="og:image" content="https://www.worthmont.com/assets/hero-downtown.jpg"><meta name="twitter:card" content="summary_large_image">\n%s\n<style>html{scroll-behavior:smooth}.rail{position:fixed;right:14px;top:50%%;transform:translateY(-50%%);height:min(40vh,320px);width:8px;z-index:40}.rail .trk,.rail .fil{position:absolute;left:3.5px;top:0;bottom:0;width:1px;border-radius:1px}.rail .trk{background:rgba(143,184,224,.22)}.rail .fil{background:#8FB8E0;transform-origin:top;transform:scaleY(var(--p,0))}.rail a{position:absolute;left:0;width:8px;height:8px;margin-top:-4px;border-radius:50%%;background:#0A1A33;border:1.5px solid rgba(143,184,224,.45);transition:background .3s,border-color .3s,transform .3s}.rail a.on{background:#8FB8E0;border-color:#8FB8E0}.rail a.cur{transform:scale(1.3)}.rail a span{position:absolute;right:16px;top:50%%;transform:translate(6px,-50%%);white-space:nowrap;font:600 10px Inter,Arial,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:#E8F0F8;background:rgba(7,19,38,.8);padding:4px 8px;border-radius:999px;opacity:0;pointer-events:none;transition:opacity .3s,transform .3s}.rail a.flash span,.rail a:hover span{opacity:1;transform:translate(0,-50%%)}.topbar{display:none}@media(max-width:860px){.rail{display:none}.topbar{display:block;position:fixed;left:0;top:0;height:3px;width:100%%;z-index:70;background:#8FB8E0;transform-origin:left;transform:scaleX(var(--p,0))}}</style>\n</head>\n<body>\n%s\n%s</body>\n</html>\n') % (title, desc, helmet.strip(), body.strip(), extra_js)
    if 'id="filter"' in out:
        out=out.replace('</body>', open('/home/claude/wm/src/scroll_polyfill.js').read()+'</body>')
    return img(out)


hero_js = '''<div class="topbar" aria-hidden="true"></div>
<nav class="rail" aria-label="Page sections"><div class="trk"></div><div class="fil"></div></nav>
<script>
(function(){var S=[['top','Intro'],['filter','How we choose'],['strategies','Strategies'],['services','Services'],['proof','Track record'],['team','Team'],['insights','Insights'],['contact','Talk to us']];
var last=-1,tm,rail=document.querySelector('.rail'),bar=document.querySelector('.topbar'),root=document.documentElement,links=[];
S.forEach(function(s,i){var a=document.createElement('a');a.href='#'+s[0];a.style.top=(i/(S.length-1)*100)+'%';a.innerHTML='<span>'+s[1]+'</span>';a.setAttribute('aria-label',s[1]);rail.appendChild(a);links.push(a);});
var els=S.map(function(s){return document.getElementById(s[0]);});
function upd(){var y=window.scrollY+window.innerHeight*0.4,i=0;for(var j=0;j<els.length;j++){if(els[j]&&els[j].offsetTop<=y)i=j;}
var a=els[i],b=els[i+1],f=0;if(b){f=Math.min(1,Math.max(0,(y-a.offsetTop)/(b.offsetTop-a.offsetTop)));}
var p=(i+f)/(S.length-1);rail.style.setProperty('--p',p);var doc=root.scrollHeight-window.innerHeight;bar.style.setProperty('--p',doc>0?window.scrollY/doc:0);
links.forEach(function(l,k){l.classList.toggle('on',k<=i);l.classList.toggle('cur',k===i);});if(i!==last){var L=links[i];last=i;links.forEach(function(x){x.classList.remove('flash')});L.classList.add('flash');clearTimeout(tm);tm=setTimeout(function(){L.classList.remove('flash')},1800);}}
window.addEventListener('scroll',upd,{passive:true});window.addEventListener('resize',upd);upd();})();
</script>
<script>
(function(){var h=document.getElementById('hero');if(!h)return;h.addEventListener('mousemove',function(e){var r=h.getBoundingClientRect();h.style.setProperty('--mx',(e.clientX-r.left)+'px');h.style.setProperty('--my',(e.clientY-r.top)+'px');});})();
(function(){var els=document.querySelectorAll('.cnt');if(!('IntersectionObserver' in window))return;var io=new IntersectionObserver(function(en){en.forEach(function(x){if(!x.isIntersecting)return;io.unobserve(x.target);var el=x.target,to=+el.dataset.to,t0=performance.now();function f(t){var p=Math.min(1,(t-t0)/1600);el.textContent=Math.round(to*(1-Math.pow(1-p,3)));if(p<1)requestAnimationFrame(f);}requestAnimationFrame(f);});},{threshold:.6});els.forEach(function(el){el.textContent='0';io.observe(el);});})();
</script>
'''
import os
os.makedirs('/home/claude/wm/site', exist_ok=True)
open('/home/claude/wm/site/index.html', 'w').write(convert('/home/claude/wm/src/Main.dc.html', 'Worthmont | Dubai Real Estate Advisory. Strategy first. Property second.', 'Dubai-based real estate advisory for international investors. We filter the market down to the few properties that fit what your capital needs to achieve.', hero_js))
open('/home/claude/wm/site/index-signal.html', 'w').write(convert('/home/claude/wm/src/Main.dc.html', 'Worthmont | Dubai Real Estate Advisory. Strategy first. Property second.', 'Dubai-based real estate advisory for international investors. We filter the market down to the few properties that fit what your capital needs to achieve.', hero_js, hero='hero_signal.html'))
print('ok')
