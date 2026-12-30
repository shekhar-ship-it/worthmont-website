#!/usr/bin/env python3
"""Builds site/faq/index.html from content/faq.json."""
import json, os, re, html

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(ROOT, 'content', 'faq.json'), encoding='utf-8'))
OUT = os.path.join(ROOT, 'site', 'faq')
os.makedirs(OUT, exist_ok=True)

INS_DIR = os.path.join(ROOT, 'content', 'insights')
TITLES = {}
for f in os.listdir(INS_DIR):
    if f.endswith('.md'):
        m = re.search(r'^title:\s*(.+)$', open(os.path.join(INS_DIR, f), encoding='utf-8').read(), re.M)
        TITLES[f[:-3]] = m.group(1).strip() if m else f[:-3]

E = lambda s: html.escape(s or '', quote=True)


def inline(s):
    s = E(s)
    s = re.sub(r'\[\[tbc:(.+?)\]\]', r'<mark class="tbc" title="To confirm before going live">\1</mark>', s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])', r'<em>\1</em>', s)
    return s


def plain(s):
    s = re.sub(r'\[\[tbc:(.+?)\]\]', r'\1', s)
    return re.sub(r'\*+', '', s).replace('\n- ', ' ').lstrip('- ')


def para(p):
    lines = p.split('\n')
    if all(l.startswith('- ') for l in lines):
        return '<ul>' + ''.join(f'<li>{inline(l[2:])}</li>' for l in lines) + '</ul>'
    return f'<p>{inline(p)}</p>'


topics = DATA['topics']
flat = [(t, q) for t in topics for q in t['qs']]
TOTAL = len(flat)

# ---------- sections ----------
sections = []
qnum = 0
for ti, t in enumerate(topics):
    cards = []
    for q in t['qs']:
        qnum += 1
        nxt = flat[qnum] if qnum < TOTAL else None
        body = ''.join(para(p) for p in q['a'])
        stat = ''
        if q.get('stat'):
            stat = f'<div class="stat"><b>{inline(q["stat"]["n"])}</b><span>{inline(q["stat"]["l"])}</span></div>'
        link = ''
        if q.get('link'):
            link = f'<a class="guide" href="../insights/{E(q["link"])}.html"><span>Read the full guide</span><em>{E(TITLES.get(q["link"], ""))}</em></a>'
        cta = ''
        if q.get('cta'):
            cta = f'<a class="qcta" href="{E(q["cta"]["h"])}">{E(q["cta"]["t"])} <i>→</i></a>'
        src = f'<p class="src">Source: {E(q["src"])}</p>' if q.get('src') else ''
        up = ''
        if nxt:
            up = f'<button class="next" data-go="{E(nxt[1]["id"])}"><span>Up next</span>{E(nxt[1]["q"])}<i>→</i></button>'
        cards.append(f'''<article class="qa" id="{E(q['id'])}" data-topic="{E(t['id'])}">
<h3><button class="qh" aria-expanded="false" aria-controls="{E(q['id'])}-a"><span class="no">{qnum:02d}</span><span class="qt">{E(q['q'])}{'<span class=vb>▶ Video</span>' if q.get('video') else ''}</span><span class="pm" aria-hidden="true"></span></button></h3>
<div class="ab" id="{E(q['id'])}-a" role="region" hidden><div class="abi">
<div class="vid{' has' if q.get('video') else ''}" data-video="{E(q.get('video',''))}" style="--poster:url('{E(q.get('poster') or t['img'])}')"><button class="play" aria-label="Play the video answer"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 5.5v13l11-6.5z"/></svg></button><div class="vl"><b>Watch the answer</b><span>{(str(q.get('dur'))+'-second video') if q.get('video') else 'Video coming soon'}</span></div></div>
<div class="tx">{body}{stat}{src}<div class="acts">{link}{cta}</div>{up}</div>
</div></div></article>''')
    count = len(t['qs'])
    sections.append(f'''<section class="topic" id="t-{E(t['id'])}" data-topic="{E(t['id'])}">
<header class="th" style="--img:url('{E(t['img'])}')"><span class="tn">{ti+1:02d}</span><div><h2 class="serif">{E(t['title'])}</h2><p>{E(t['lede'])} <span class="cnt">{count} questions</span></p></div></header>
{''.join(cards)}</section>''')
    if ti in (1, 3, 5):
        msgs = {1: ('Rather talk it through?', 'A 30-minute call with a RERA-licensed advisor, built around your goals, not a project pitch.'),
                3: ('Want these numbers applied to your budget?', 'We will model real units against your goals, with net yields, costs and exit, before you commit to anything.'),
                5: ('Curious what this looks like for your capital?', 'Tell us what you need your money to achieve. We will show you the few properties built to do it.')}
        h, p = msgs[ti]
        sections.append(f'''<aside class="midcta rv"><div><p class="k">Strategy call</p><h3 class="serif">{h}</h3><p>{p}</p></div><div class="mb"><a class="btn" href="../index.html#contact">Book a strategy call</a><a class="wa" href="https://wa.me/971569307073">or WhatsApp us</a></div></aside>''')

rail = ''.join(f'<a href="#t-{E(t["id"])}" data-topic="{E(t["id"])}"><span class="rn">{i+1:02d}</span><span class="rt">{E(t["title"])}</span><span class="rp" data-of="{len(t["qs"])}"><i></i></span></a>' for i, t in enumerate(topics))
chips = ''.join(f'<a href="#t-{E(t["id"])}">{E(t["title"])} <span>{len(t["qs"])}</span></a>' for t in topics)
stats = ''.join(f'<div class="sc rv"><b class="serif">{E(s["n"])}</b><p>{E(s["l"])}</p><span>{E(s["s"])}</span></div>' for s in DATA['stats'])

index = [{'id': q['id'], 't': t['title'], 'q': q['q'], 'x': ' '.join(plain(p) for p in q['a'])} for t, q in flat]
ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
    {'@type': 'Question', 'name': q['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': ' '.join(plain(p) for p in q['a'])}}
    for t, q in flat if 'tbc' not in ''.join(q['a'])]}

CSS = r'''
:root{--bg:#071326;--p1:#0A1A33;--p2:#0E2244;--ln:rgba(214,230,245,.12);--tx:#E9F0F8;--mu:#9DB0C7;--ac:#8FB8E0;--wm:#E7A28B;--serif:'Cormorant Garamond',Georgia,serif}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:96px}body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.65 Inter,system-ui,Arial,sans-serif;-webkit-font-smoothing:antialiased}
a{color:inherit}.serif{font-family:var(--serif);font-weight:500}.wrap{max-width:1280px;margin:0 auto;padding:0 28px}
.bar{position:fixed;left:0;top:0;height:2px;width:0;background:linear-gradient(90deg,var(--wm),var(--ac));z-index:80;transition:width .5s ease}
.hdr{position:fixed;inset:0 0 auto;z-index:70;transition:background .3s,backdrop-filter .3s}.hdr.s{background:rgba(7,19,38,.82);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);border-bottom:1px solid var(--ln)}
.hdr .wrap{display:flex;align-items:center;justify-content:space-between;height:76px}.hdr img{height:24px;display:block;filter:brightness(0) invert(1)}
.hdr nav{display:flex;gap:30px;font-size:14.5px}.hdr nav a{text-decoration:none;color:rgba(233,240,248,.82)}.hdr nav a:hover,.hdr nav a.on{color:#fff}.hdr nav a.on{border-bottom:1px solid var(--ac);padding-bottom:3px}
.btn{display:inline-block;background:#D6E6F5;color:#0A1A33;text-decoration:none;font-weight:600;font-size:14.5px;padding:12px 22px;border-radius:999px;transition:transform .2s,box-shadow .2s;white-space:nowrap}.btn:hover{transform:translateY(-1px);box-shadow:0 10px 30px rgba(143,184,224,.3)}
/* hero */
.hero{position:relative;padding:168px 0 64px;overflow:hidden}
.hero::before{content:"";position:absolute;inset:0;background:url('../assets/hero-downtown.jpg') center 62%/cover;opacity:.62;transform:scale(1.06);animation:drift 30s ease-in-out infinite alternate}
.hero::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(7,19,38,.92) 0%,rgba(7,19,38,.55) 45%,rgba(7,19,38,.15) 80%),linear-gradient(180deg,rgba(7,19,38,.35),transparent 30%,var(--bg) 96%)}
@keyframes drift{to{transform:scale(1.12) translate(-1.5%,-1%)}}
.hero .wrap{position:relative;z-index:2}.k{margin:0 0 14px;font-size:12.5px;letter-spacing:.26em;text-transform:uppercase;color:var(--ac);font-weight:600}
.hero h1{margin:0;font-size:clamp(46px,7vw,100px);line-height:.98;letter-spacing:-.01em}.hero h1 em{color:var(--ac)}
.hero .l{max-width:560px;margin:22px 0 34px;font-size:18px;color:#C3D2E3}
.search{position:relative;max-width:640px}.search input{width:100%;font:inherit;font-size:17px;color:#fff;background:rgba(14,34,68,.66);border:1px solid rgba(214,230,245,.24);border-radius:18px;padding:19px 22px 19px 56px;outline:none;-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);transition:border-color .2s,box-shadow .2s}
.search input:focus{border-color:var(--ac);box-shadow:0 0 0 4px rgba(143,184,224,.15)}.search input::placeholder{color:#8EA2BB}
.search svg{z-index:3;position:absolute;left:20px;top:50%;width:20px;height:20px;transform:translateY(-50%);stroke:var(--ac);fill:none;stroke-width:2}
.res{position:absolute;left:0;right:0;top:calc(100% + 8px);background:#0C1F3E;border:1px solid rgba(214,230,245,.18);border-radius:16px;box-shadow:0 30px 80px rgba(0,0,0,.5);padding:8px;max-height:380px;overflow:auto;z-index:20;display:none}
.res.on{display:block}.res a{display:block;padding:11px 14px;border-radius:10px;text-decoration:none}.res a:hover,.res a.f{background:rgba(143,184,224,.12)}.res small{display:block;color:var(--ac);font-size:11px;letter-spacing:.14em;text-transform:uppercase}.res mark{background:rgba(143,184,224,.3);color:#fff;border-radius:3px}.res .none{padding:14px;color:var(--mu)}
.chips{display:flex;flex-wrap:wrap;gap:10px;margin-top:22px}.chips a{font-size:13.5px;text-decoration:none;color:#D6E3F1;padding:8px 14px;border:1px solid var(--ln);border-radius:999px;background:rgba(10,26,51,.5);transition:border-color .2s,background .2s}.chips a:hover{border-color:var(--ac);background:rgba(143,184,224,.1)}.chips a span{color:var(--ac);margin-left:4px;font-size:12px}
.prog{display:flex;align-items:center;gap:12px;margin-top:30px;font-size:13.5px;color:var(--mu)}.prog .r{width:38px;height:38px}.prog b{color:#fff;font-weight:600}
/* stats */
.stats{display:grid;grid-template-columns:repeat(6,1fr);gap:14px;margin:26px auto 0}
.sc{padding:22px 18px 18px;border:1px solid var(--ln);border-radius:18px;background:linear-gradient(180deg,rgba(14,34,68,.7),rgba(10,26,51,.4))}
.sc b{display:block;font-size:clamp(28px,2.5vw,40px);line-height:1;color:#fff;white-space:nowrap}.sc p{margin:10px 0 8px;font-size:13px;line-height:1.45;color:#C3D2E3}.sc span{font-size:10.5px;letter-spacing:.08em;text-transform:uppercase;color:#6F86A3}
/* layout */
.main{display:grid;grid-template-columns:250px minmax(0,1fr);gap:56px;padding:72px 28px 40px}.main>main{min-width:0}
.rail{position:sticky;top:104px;align-self:start;display:flex;flex-direction:column;gap:2px}.rail p{margin:0 0 12px;font-size:11.5px;letter-spacing:.22em;text-transform:uppercase;color:#6F86A3}
.rail a{display:grid;grid-template-columns:28px 1fr;gap:2px 8px;text-decoration:none;padding:10px 12px;border-radius:12px;color:var(--mu);transition:background .2s,color .2s}
.rail a:hover{color:#fff}.rail a.on{background:rgba(143,184,224,.1);color:#fff}.rn{font-size:12px;color:#6F86A3;padding-top:2px}.rt{font-size:14.5px}
.rp{grid-column:2;height:2px;background:rgba(214,230,245,.1);border-radius:2px;overflow:hidden;margin-top:6px}.rp i{display:block;height:100%;width:0;background:var(--ac);transition:width .5s}
.rail .rb{margin-top:20px;padding:16px;border:1px solid var(--ln);border-radius:14px;font-size:13px;color:var(--mu)}.rail .rb a{display:inline;padding:0;color:var(--ac);text-decoration:underline;text-underline-offset:3px}
/* topics */
.topic{margin-bottom:72px}.th{position:relative;display:flex;gap:22px;align-items:flex-end;min-height:220px;padding:28px 30px;border-radius:24px;overflow:hidden;margin-bottom:18px;isolation:isolate}
.th::before{content:"";position:absolute;inset:0;background:var(--img) center/cover;z-index:-2;transform:scale(1.03);transition:transform 1.2s ease}.topic:hover .th::before{transform:scale(1.07)}
.th::after{content:"";position:absolute;inset:0;background:linear-gradient(100deg,rgba(7,19,38,.92) 25%,rgba(7,19,38,.45));z-index:-1}
.tn{font-family:var(--serif);font-size:64px;line-height:.8;color:rgba(143,184,224,.5)}.th h2{margin:0;font-size:clamp(34px,3.6vw,50px);line-height:1}.th p{margin:8px 0 0;color:#C3D2E3}.cnt{margin-left:8px;font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--ac)}
.qa{border-bottom:1px solid var(--ln)}.qa h3{margin:0}
.qh{all:unset;box-sizing:border-box;cursor:pointer;display:grid;grid-template-columns:46px 1fr 30px;align-items:center;gap:10px;width:100%;padding:22px 6px;transition:color .2s}
.qh:focus-visible{outline:2px solid var(--ac);outline-offset:4px;border-radius:8px}
.no{font-size:12.5px;color:#6F86A3;font-variant-numeric:tabular-nums}.qt{font-family:var(--serif);font-size:clamp(21px,1.9vw,26px);line-height:1.22;color:#F4F8FC;transition:color .2s}
.qh:hover .qt{color:var(--ac)}.vb{display:inline-block;vertical-align:middle;margin-left:12px;font:600 11px Inter,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:#0A1A33;background:#8FB8E0;padding:4px 9px;border-radius:999px;position:relative;top:-3px}.qa.seen .no::after{content:"  ✓";color:var(--ac)}
.pm{position:relative;width:30px;height:30px;border-radius:50%;border:1px solid rgba(214,230,245,.25);transition:transform .35s,background .2s,border-color .2s}.pm::before,.pm::after{content:"";position:absolute;left:50%;top:50%;width:11px;height:1.5px;margin:-.75px 0 0 -5.5px;background:#D6E6F5;transition:transform .35s}.pm::after{transform:rotate(90deg)}
.qa.open .pm{background:var(--ac);border-color:var(--ac);transform:rotate(180deg)}.qa.open .pm::before,.qa.open .pm::after{background:#0A1A33}.qa.open .pm::after{transform:rotate(0)}.qa.open .qt{color:#fff}
.ab{overflow:hidden}.ab[hidden]{display:block!important;height:0}.abi{display:grid;grid-template-columns:200px 1fr;gap:34px;padding:4px 6px 34px 62px}
.vid{position:relative;aspect-ratio:9/16;border-radius:18px;overflow:hidden;background:var(--poster) center/cover;box-shadow:0 24px 60px rgba(0,0,0,.45);align-self:start;isolation:isolate}
.vid::before{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(7,19,38,.2),rgba(7,19,38,.85));z-index:-1}.vid.has::before{background:linear-gradient(180deg,rgba(7,19,38,0) 55%,rgba(7,19,38,.85))}
.play{all:unset;cursor:pointer;position:absolute;left:50%;top:44%;width:62px;height:62px;margin:-31px;border-radius:50%;display:grid;place-items:center;background:rgba(255,255,255,.16);border:1px solid rgba(255,255,255,.5);-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);transition:transform .25s,background .25s}
.play:hover{transform:scale(1.08);background:rgba(255,255,255,.28)}.play svg{width:24px;height:24px;fill:#fff;margin-left:3px}.play::after{content:"";position:absolute;inset:-8px;border-radius:50%;border:1px solid rgba(255,255,255,.35);animation:ping 2.2s ease-out infinite}
@keyframes ping{from{transform:scale(.9);opacity:1}to{transform:scale(1.35);opacity:0}}
.vl{position:absolute;left:14px;right:14px;bottom:14px}.vl b{display:block;font-size:13.5px}.vl span{font-size:11.5px;color:#C3D2E3}
.vid video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:5;background:#071326}.vid.playing .play,.vid.playing .vl{display:none}
.tx{max-width:680px;font-size:16.5px;color:#D3DFEC}.tx p{margin:0 0 14px}.tx strong{color:#fff;font-weight:600}.tx em{font-family:var(--serif);font-size:1.12em;color:var(--ac)}
.tx ul{margin:0 0 16px;padding:0;list-style:none}.tx li{position:relative;padding-left:22px;margin-bottom:8px}.tx li::before{content:"";position:absolute;left:2px;top:.72em;width:8px;height:1.5px;background:var(--ac)}
.stat{display:flex;align-items:center;gap:18px;margin:20px 0 8px;padding:16px 20px;border-radius:16px;background:linear-gradient(90deg,rgba(143,184,224,.12),rgba(143,184,224,.02));border:1px solid rgba(143,184,224,.2)}
.stat b{font-family:var(--serif);font-weight:500;font-size:40px;line-height:1;color:#fff;white-space:nowrap}.stat span{font-size:14px;color:#C3D2E3;line-height:1.4}
.src{margin:6px 0 0;font-size:12px;color:#6F86A3}
.acts{display:flex;flex-wrap:wrap;gap:12px;margin-top:18px}
.guide{display:flex;flex-direction:column;gap:2px;text-decoration:none;padding:12px 16px;border-radius:14px;border:1px solid var(--ln);max-width:420px;transition:border-color .2s,background .2s}.guide:hover{border-color:var(--ac);background:rgba(143,184,224,.06)}
.guide span{font-size:11.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--ac)}.guide em{font-style:normal;font-size:14px;color:#E9F0F8;line-height:1.35}
.qcta{align-self:center;text-decoration:none;font-weight:600;font-size:14.5px;color:#0A1A33;background:#D6E6F5;padding:12px 20px;border-radius:999px}.qcta i{font-style:normal}
.next{all:unset;cursor:pointer;display:block;margin-top:24px;padding-top:18px;border-top:1px dashed var(--ln);font-family:var(--serif);font-size:20px;color:#E9F0F8;transition:color .2s}
.next span{display:block;font-family:Inter,sans-serif;font-size:11.5px;letter-spacing:.18em;text-transform:uppercase;color:#6F86A3;margin-bottom:4px}.next i{font-style:normal;margin-left:10px;color:var(--ac);display:inline-block;transition:transform .2s}.next:hover{color:var(--ac)}.next:hover i{transform:translateX(5px)}
mark.tbc{background:none;color:inherit}.review mark.tbc{background:rgba(231,162,139,.18);box-shadow:inset 0 -2px 0 #E7A28B;border-radius:3px;padding:0 2px}
.review mark.tbc::after{content:"confirm";font:600 9px Inter,sans-serif;letter-spacing:.1em;text-transform:uppercase;color:#E7A28B;margin-left:4px;vertical-align:super}
/* mid ctas */
.midcta{display:flex;align-items:center;justify-content:space-between;gap:30px;margin:-24px 0 72px;padding:30px 34px;border-radius:24px;border:1px solid rgba(143,184,224,.22);background:radial-gradient(ellipse at 100% 0,rgba(143,184,224,.16),transparent 60%),rgba(10,26,51,.7)}
.midcta h3{margin:0 0 6px;font-size:30px;line-height:1.1}.midcta p{margin:0;color:var(--mu);max-width:520px}.midcta .k{margin-bottom:8px}.mb{display:flex;flex-direction:column;align-items:center;gap:8px}.wa{font-size:13px;color:var(--mu)}
/* end */
.end{position:relative;margin:30px 0 0;padding:110px 0;text-align:center;overflow:hidden;border-top:1px solid var(--ln)}
.end::before{content:"";position:absolute;inset:0;background:url('../assets/hero-downtown.jpg') center/cover;opacity:.18}.end::after{content:"";position:absolute;inset:0;background:radial-gradient(ellipse at center,transparent,var(--bg) 75%)}
.end .wrap{position:relative;z-index:2}.end h2{margin:0;font-size:clamp(40px,5.4vw,72px);line-height:1.02}.end h2 em{color:var(--ac)}.end p{max-width:560px;margin:18px auto 30px;color:#C3D2E3;font-size:17.5px}
.end .row{display:flex;gap:14px;justify-content:center;flex-wrap:wrap}.ghost{display:inline-block;text-decoration:none;font-weight:600;font-size:14.5px;padding:12px 22px;border-radius:999px;border:1px solid rgba(214,230,245,.4)}
.ft{border-top:1px solid var(--ln);padding:28px 0;font-size:13px;color:#6F86A3}.ft .wrap{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap}.ft a{color:#9DB0C7;text-decoration:none}
/* floating nudge */
.nudge{position:fixed;left:24px;bottom:24px;z-index:60;display:flex;align-items:center;gap:12px;padding:10px 10px 10px 18px;border-radius:999px;background:rgba(12,31,62,.92);border:1px solid rgba(143,184,224,.3);-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);box-shadow:0 20px 50px rgba(0,0,0,.45);font-size:14px;transform:translateY(140%);opacity:0;transition:transform .5s cubic-bezier(.2,.8,.2,1),opacity .4s}
.nudge.on{transform:none;opacity:1}.nudge a{text-decoration:none;font-weight:600;color:#0A1A33;background:#D6E6F5;padding:9px 16px;border-radius:999px;white-space:nowrap}.nudge button{all:unset;cursor:pointer;width:26px;height:26px;border-radius:50%;display:grid;place-items:center;color:#8EA2BB;font-size:16px}
.toast{position:fixed;left:50%;bottom:28px;z-index:90;transform:translate(-50%,30px);opacity:0;padding:12px 20px;border-radius:999px;background:#E9F0F8;color:#0A1A33;font-size:14px;font-weight:500;box-shadow:0 20px 50px rgba(0,0,0,.4);transition:opacity .3s,transform .3s;pointer-events:none}.toast.on{opacity:1;transform:translate(-50%,0)}
.rv{opacity:0;transform:translateY(16px);transition:opacity .8s ease,transform .8s ease}.rv.in{opacity:1;transform:none}
/* responsive */
@media(max-width:1180px){.stats{grid-template-columns:repeat(3,1fr)}.hdr nav{gap:20px}}
@media(max-width:980px){.main{grid-template-columns:minmax(0,1fr);gap:0;padding-top:28px}.rail{display:none}.hdr nav{display:none}
.mrail{position:sticky;top:76px;z-index:40;display:flex;gap:8px;overflow-x:auto;padding:12px 20px;margin:0 -28px 26px;background:rgba(7,19,38,.9);-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);border-bottom:1px solid var(--ln);scrollbar-width:none}.mrail::-webkit-scrollbar{display:none}
.mrail a{flex:none;font-size:13px;text-decoration:none;color:var(--mu);padding:7px 13px;border-radius:999px;border:1px solid var(--ln)}.mrail a.on{color:#0A1A33;background:#D6E6F5;border-color:#D6E6F5}}
@media(min-width:981px){.mrail{display:none}}
@media(max-width:720px){.vid.playing{height:auto;aspect-ratio:9/16;max-width:320px}.wrap{padding:0 20px}.hero{padding:124px 0 40px}.hero .l{font-size:16px}.stats{grid-template-columns:repeat(2,1fr);gap:10px}.sc{padding:16px 14px}.sc b{font-size:28px}.sc p{font-size:12px}
.main{padding:20px 20px 30px}.mrail{margin:0 -20px 22px;padding:10px 16px}.th{min-height:170px;padding:22px;border-radius:20px}.tn{font-size:44px}
.qh{grid-template-columns:34px 1fr 28px;padding:18px 0}.abi{grid-template-columns:1fr;gap:18px;padding:0 0 28px}
.vid{aspect-ratio:auto;height:84px;border-radius:14px;display:flex;align-items:center}.play{position:relative;left:auto;top:auto;margin:0 14px;width:48px;height:48px;flex:none}.play svg{width:18px;height:18px}.vl{position:static}
.stat b{font-size:32px}.midcta{flex-direction:column;align-items:flex-start;padding:24px;margin:-30px 0 56px}.midcta h3{font-size:26px}.mb{align-items:flex-start}
.hdr .btn{padding:9px 14px;font-size:12.5px}.hdr img{height:17px}.nudge{left:12px;right:12px;bottom:12px;justify-content:space-between}.end{padding:80px 0}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important;scroll-behavior:auto!important}.rv{opacity:1;transform:none}}
'''

JS = r'''
(function(){
var host=location.hostname;if(host!=='www.worthmont.com'&&host!=='worthmont.com')document.documentElement.classList.add('review');
var TOTAL=%TOTAL%,IDX=%INDEX%;
var store={get:function(){try{return JSON.parse(localStorage.getItem('wm_faq_seen')||'[]')}catch(e){return []}},set:function(a){try{localStorage.setItem('wm_faq_seen',JSON.stringify(a))}catch(e){}}};
var seen=store.get();
var hdr=document.querySelector('.hdr'),bar=document.querySelector('.bar');
function upd(){var n=seen.length;bar.style.width=(n/TOTAL*100)+'%';document.querySelectorAll('[data-seen]').forEach(function(e){e.textContent=n});
 var c=document.querySelector('.prog circle.f');if(c){var L=2*Math.PI*16;c.style.strokeDasharray=L;c.style.strokeDashoffset=L*(1-n/TOTAL);}
 document.querySelectorAll('.rail > a').forEach(function(a){var t=a.dataset.topic,of=+a.querySelector('.rp').dataset.of,k=0;document.querySelectorAll('.qa[data-topic="'+t+'"]').forEach(function(q){if(seen.indexOf(q.id)>-1){k++;q.classList.add('seen')}});a.querySelector('.rp i').style.width=(k/of*100)+'%';});
 if(n>=3&&!sessionStorageGet())document.querySelector('.nudge').classList.add('on');}
function sessionStorageGet(){try{return sessionStorage.getItem('wm_nudge_x')}catch(e){return null}}
function mark(id){if(seen.indexOf(id)<0){seen.push(id);store.set(seen);upd();}}
function setOpen(qa,open,instant){var b=qa.querySelector('.qh'),ab=qa.querySelector('.ab');
 if(open){ab.hidden=false;qa.classList.add('open');b.setAttribute('aria-expanded','true');var h=ab.scrollHeight;if(instant){ab.style.height='auto'}else{ab.style.height='0px';requestAnimationFrame(function(){ab.style.transition='height .5s cubic-bezier(.2,.8,.2,1)';ab.style.height=h+'px';});setTimeout(function(){ab.style.height='auto'},520);}mark(qa.id);}
 else{ab.style.height=ab.scrollHeight+'px';requestAnimationFrame(function(){ab.style.transition='height .4s ease';ab.style.height='0px'});qa.classList.remove('open');b.setAttribute('aria-expanded','false');setTimeout(function(){if(!qa.classList.contains('open'))ab.hidden=true},420);}}
function go(id,instant){var qa=document.getElementById(id);if(!qa)return;if(!qa.classList.contains('open'))setOpen(qa,true,instant);setTimeout(function(){var y=qa.getBoundingClientRect().top+scrollY-(innerWidth<981?132:96);window.scrollTo({top:y,behavior:instant?'auto':'smooth'});},instant?0:60);history.replaceState(null,'','#'+id);}
document.querySelectorAll('.qh').forEach(function(b){b.addEventListener('click',function(){var qa=b.closest('.qa');var o=!qa.classList.contains('open');setOpen(qa,o);if(o)history.replaceState(null,'','#'+qa.id);});});
document.querySelectorAll('.next').forEach(function(b){b.addEventListener('click',function(){var cur=b.closest('.qa');setOpen(cur,false);setTimeout(function(){go(b.dataset.go)},430)})});
var toast=document.querySelector('.toast'),tt;function say(m){toast.textContent=m;toast.classList.add('on');clearTimeout(tt);tt=setTimeout(function(){toast.classList.remove('on')},2600)}
document.querySelectorAll('.vid').forEach(function(v){v.querySelector('.play').addEventListener('click',function(){var src=v.dataset.video;if(!src){say('Video answers are coming soon. The full answer is right here.');return}
 if(v.querySelector('video'))return;var el=document.createElement('video');el.src=src;el.controls=true;el.autoplay=true;el.playsInline=true;v.appendChild(el);v.classList.add('playing');});});
/* search */
var inp=document.getElementById('q'),res=document.querySelector('.res'),fi=-1;
function esc(s){return s.replace(/[&<>"]/g,function(c){return{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]})}
function hl(s,w){s=esc(s);w.forEach(function(x){if(x.length>1)s=s.replace(new RegExp('('+x.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')+')','ig'),'<mark>$1</mark>')});return s}
inp.addEventListener('input',function(){var v=inp.value.trim().toLowerCase();fi=-1;if(v.length<2){res.classList.remove('on');return}var w=v.split(/\s+/);
 var r=IDX.map(function(o){var s=0,ql=o.q.toLowerCase(),xl=o.x.toLowerCase();w.forEach(function(x){if(ql.indexOf(x)>-1)s+=3;else if(xl.indexOf(x)>-1)s+=1;else s-=5});return{o:o,s:s}}).filter(function(r){return r.s>0}).sort(function(a,b){return b.s-a.s}).slice(0,7);
 res.innerHTML=r.length?r.map(function(r){return '<a href="#'+r.o.id+'" data-id="'+r.o.id+'"><small>'+esc(r.o.t)+'</small>'+hl(r.o.q,w)+'</a>'}).join(''):'<div class="none">No exact match. Try “visa”, “yield”, “mortgage” or “fees”, or <a href="../index.html#contact" style="display:inline;padding:0;color:#8FB8E0">ask an advisor</a>.</div>';res.classList.add('on');});
res.addEventListener('click',function(e){var a=e.target.closest('a[data-id]');if(!a)return;e.preventDefault();res.classList.remove('on');inp.blur();go(a.dataset.id)});
inp.addEventListener('keydown',function(e){var L=res.querySelectorAll('a[data-id]');if(!L.length)return;if(e.key==='ArrowDown'||e.key==='ArrowUp'){e.preventDefault();fi=(fi+(e.key==='ArrowDown'?1:-1)+L.length)%L.length;L.forEach(function(a,i){a.classList.toggle('f',i===fi)})}if(e.key==='Enter'){e.preventDefault();var a=L[Math.max(fi,0)];res.classList.remove('on');inp.blur();go(a.dataset.id)}if(e.key==='Escape')res.classList.remove('on')});
document.addEventListener('click',function(e){if(!e.target.closest('.search'))res.classList.remove('on')});
document.addEventListener('keydown',function(e){if(e.key==='/'&&document.activeElement!==inp){e.preventDefault();inp.focus()}});
/* active topic + header */
var topics=[].slice.call(document.querySelectorAll('.topic'));
function onScroll(){hdr.classList.toggle('s',scrollY>40);var cur=null;topics.forEach(function(t){if(t.getBoundingClientRect().top<innerHeight*.4)cur=t.dataset.topic});
 document.querySelectorAll('.rail > a,.mrail a').forEach(function(a){var on=(a.dataset.topic===cur);if(a.classList.contains('on')!==on){a.classList.toggle('on',on);if(on&&a.parentNode.classList.contains('mrail'))a.parentNode.scrollTo({left:a.offsetLeft-20,behavior:'smooth'})}});}
addEventListener('scroll',onScroll,{passive:true});onScroll();
var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting){e.target.classList.add('in');io.unobserve(e.target)}})},{threshold:.15});document.querySelectorAll('.rv').forEach(function(e){io.observe(e)});
document.querySelector('.nudge button').addEventListener('click',function(){document.querySelector('.nudge').classList.remove('on');try{sessionStorage.setItem('wm_nudge_x','1')}catch(e){}});
upd();
if(location.hash.length>1){var id=decodeURIComponent(location.hash.slice(1));if(document.getElementById(id)&&document.getElementById(id).classList.contains('qa'))setTimeout(function(){go(id,true)},50)}
})();
'''.replace('%TOTAL%', str(TOTAL)).replace('%INDEX%', json.dumps(index, ensure_ascii=False))

page = f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Investor FAQ | Worthmont: Dubai real estate, answered clearly</title>
<meta name="description" content="{TOTAL} straight answers on buying, owning and earning from Dubai property: costs, off-plan protection, yields, the Golden Visa, tax and more.">
<meta property="og:title" content="Investor FAQ | Worthmont"><meta property="og:description" content="Every question about investing in Dubai property, answered clearly.">
<meta property="og:type" content="website"><meta property="og:site_name" content="Worthmont"><meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>{CSS}</style></head>
<body>
<div class="bar" aria-hidden="true"></div>
<header class="hdr"><div class="wrap"><a href="../index.html" aria-label="Worthmont home"><img src="../assets/logo.png" alt="Worthmont"></a>
<nav aria-label="Main"><a href="../index.html#filter">How we choose</a><a href="../index.html#strategies">Strategies</a><a href="../index.html#services">Services</a><a href="../insights/index.html">Insights</a><a class="on" href="./">FAQ</a></nav>
<a class="btn" href="../index.html#contact">Book a strategy call</a></div></header>
<section class="hero"><div class="wrap">
<p class="k">Investor FAQ</p>
<h1 class="serif">Every question,<br><em>answered clearly.</em></h1>
<p class="l">{TOTAL} straight answers on buying, owning and earning from Dubai property, from someone who does it every day. Read them, or watch the key ones as short videos.</p>
<div class="search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg><input id="q" type="search" autocomplete="off" placeholder="Ask anything: Golden Visa, yields, fees, mortgages…" aria-label="Search the FAQ"><div class="res" role="listbox"></div></div>
<div class="chips">{chips}</div>
<div class="prog"><svg class="r" viewBox="0 0 38 38" aria-hidden="true"><circle cx="19" cy="19" r="16" fill="none" stroke="rgba(214,230,245,.15)" stroke-width="3"/><circle class="f" cx="19" cy="19" r="16" fill="none" stroke="#8FB8E0" stroke-width="3" stroke-linecap="round" transform="rotate(-90 19 19)"/></svg><span>You've explored <b data-seen>0</b> of {TOTAL} questions</span></div>
<div class="stats">{stats}</div>
</div></section>
<div class="wrap main">
<aside class="rail" aria-label="Topics"><p>Topics</p>{rail}<div class="rb">Can't find your question? <a href="../index.html#contact">Ask an advisor</a> and we'll answer it personally.</div></aside>
<main><nav class="mrail" aria-label="Topics">{''.join(f'<a href="#t-{E(t["id"])}" data-topic="{E(t["id"])}">{E(t["title"])}</a>' for t in topics)}</nav>
{''.join(sections)}
</main></div>
<section class="end"><div class="wrap"><p class="k">Still curious?</p><h2 class="serif">The best answers are <em>about your capital.</em></h2>
<p>Thirty minutes with a RERA-licensed advisor: your goals, your options and an honest read of the market. No project pitches, no obligation.</p>
<div class="row"><a class="btn" href="../index.html#contact">Book a strategy call</a><a class="ghost" href="https://wa.me/971569307073">WhatsApp +971 56 930 7073</a></div></div></section>
<footer class="ft"><div class="wrap"><span>© Worthmont · 2102, Westburry Tower 1, Business Bay, Dubai</span><span>This FAQ is general information, not legal, tax or financial advice. Figures are the latest published at the time of writing.</span><span><a href="tel:+971569307073">+971 56 930 7073</a> · <a href="mailto:info@worthmont.com">info@worthmont.com</a></span></div></footer>
<div class="nudge" role="complementary"><span>Have a question we didn't cover?</span><a href="../index.html#contact">Ask an advisor</a><button aria-label="Dismiss">×</button></div>
<div class="toast" role="status" aria-live="polite"></div>
<script>{JS}</script>
</body></html>'''

open(os.path.join(OUT, 'index.html'), 'w', encoding='utf-8').write(page)
print('faq built:', TOTAL, 'questions')
