"""Builds site/insights/index.html (the hub) and one page per article that has its full text in content/insights."""
import os, re, html, json, markdown
from content_lib import load_posts, href

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'site', 'insights')
os.makedirs(OUT, exist_ok=True)
LOGO = '../assets/logo.png'
E = html.escape

FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,500&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'

CSS = """
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;background:#F4F8FC;color:#0A1A33;font:400 17px/1.65 Inter,Arial,sans-serif}
a{color:inherit;text-decoration:none}.serif{font-family:'Cormorant Garamond',Georgia,serif;font-weight:500;letter-spacing:-.01em}
.wrap{max-width:1280px;margin:0 auto;padding:0 24px}
.hdr{position:sticky;top:0;z-index:50;background:rgba(7,19,38,.92);backdrop-filter:blur(10px);color:#E8F0F8}
.hdr .wrap{display:flex;align-items:center;justify-content:space-between;gap:24px;height:68px}
.hdr img{height:24px;filter:brightness(0) invert(1);display:block}
.hdr nav{display:flex;gap:30px;font-size:14px;letter-spacing:.04em}.hdr nav a:hover,.hdr nav a.on{color:#fff}.hdr nav a{color:#BFD5EA}
.btn{display:inline-block;color:#0A1A33;padding:12px 22px;border-radius:999px;font-weight:600;font-size:14px;background:linear-gradient(#fff,#fff) no-repeat left/0% 100%,#D6E6F5;transition:background-size .45s cubic-bezier(.7,0,.2,1)}.btn:hover{background-size:100% 100%}
.prog{position:fixed;left:0;top:0;height:3px;width:100%;background:#8FB8E0;transform-origin:left;transform:scaleX(0);z-index:60}
@keyframes up{from{opacity:0;transform:translateY(40px)}to{opacity:1;transform:none}}
@supports (animation-timeline:view()){.rv{animation:up linear both;animation-timeline:view();animation-range:entry 0% cover 22%}}
.hero{background:#071326;color:#fff;padding:96px 0 72px;position:relative;overflow:hidden}
.hero .k{font:600 12px Inter;letter-spacing:.26em;text-transform:uppercase;color:#8FB8E0;margin:0 0 16px}
.hero h1{margin:0;font-size:clamp(44px,6vw,88px);line-height:.98}.hero h1 em{color:#A9CBEA}
.hero p.l{max-width:560px;color:#BFD5EA;margin:22px 0 0}
.feat{display:grid;grid-template-columns:1.25fr 1fr;gap:40px;align-items:center;margin-top:56px}
.feat .im{aspect-ratio:16/10;border-radius:22px;overflow:hidden;background:#12284A}
.card .im img,.feat .im img{width:100%;height:100%;object-fit:cover;display:block;transition:transform 1s cubic-bezier(.2,.7,.2,1)}
.card:hover .im img,.feat:hover .im img{transform:scale(1.06)}
.meta{font:600 12px Inter;letter-spacing:.16em;text-transform:uppercase;color:#8FB8E0}
.feat h2{margin:12px 0 0;font-size:clamp(32px,3.4vw,50px);line-height:1.05}.feat p.x{color:#BFD5EA;margin:16px 0 22px}
.more{font-weight:600;border-bottom:2px solid #8FB8E0;padding-bottom:3px}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin:56px 0 28px}
.chips button{font:500 14px Inter;padding:9px 16px;border-radius:999px;border:1px solid #C9D6E3;background:#fff;color:#33475F;cursor:pointer;transition:all .25s}
.chips button.on,.chips button:hover{background:#0A1A33;color:#fff;border-color:#0A1A33}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:36px 24px;padding-bottom:120px}
.card .im{aspect-ratio:16/10;border-radius:18px;overflow:hidden;background:#DCE6F0}
.card .meta{color:#3D6A99;margin-top:18px}.card h3{margin:8px 0 0;font-size:27px;line-height:1.15}.card p{margin:10px 0 0;color:#4A5D78;font-size:15px}
.ext{font-size:12px;color:#4A5D78;margin-top:12px;display:inline-block}
.band{background:#0A1A33;color:#fff;padding:100px 0;text-align:center}.band h2{margin:0 auto;max-width:820px;font-size:clamp(36px,5vw,70px);line-height:1.02}.band h2 em{color:#A9CBEA}.band p{color:#A9BCD3;max-width:540px;margin:18px auto 30px}
.ftr{background:#040C19;color:#A9BCD3;padding:56px 0 80px;font-size:14px}.ftr .wrap{display:flex;flex-wrap:wrap;gap:24px;justify-content:space-between}
.art-hero{background:#071326;color:#fff;padding:72px 0 0}
.art-hero .wrap{max-width:980px}.back{font-size:14px;color:#BFD5EA}.back:hover{color:#fff}
.art-hero h1{margin:22px 0 0;font-size:clamp(36px,4.6vw,64px);line-height:1.04}
.art-hero .sub{display:flex;flex-wrap:wrap;gap:14px;align-items:center;margin:22px 0 40px;color:#BFD5EA;font-size:14px}
.cover{max-width:1080px;margin:0 auto;padding:0 24px;position:relative;z-index:1}
.cover div{aspect-ratio:16/8;border-radius:24px;overflow:hidden;margin-bottom:-120px;box-shadow:0 40px 80px rgba(7,19,38,.35)}.cover img{width:100%;height:100%;object-fit:cover;display:block}
.art-wrap{max-width:1180px;margin:0 auto;padding:180px 24px 100px;display:grid;grid-template-columns:240px minmax(0,720px);gap:72px;justify-content:center}
.toc{position:sticky;top:100px;align-self:start;font-size:14px}.toc p{font:600 11px Inter;letter-spacing:.22em;color:#3D6A99;margin:0 0 14px}
.toc a{display:block;padding:7px 0 7px 14px;border-left:2px solid #D3DFEA;color:#4A5D78;line-height:1.35;transition:all .25s}.toc a.on{border-color:#0A1A33;color:#0A1A33;font-weight:600}.toc a:hover{color:#0A1A33}
.prose h2,.prose h3{font-family:'Cormorant Garamond',Georgia,serif;font-weight:500;font-size:36px;line-height:1.1;margin:56px 0 16px;letter-spacing:-.01em;scroll-margin-top:96px}
.prose p{margin:0 0 20px;color:#22344D}.prose strong{color:#0A1A33}
.prose a{color:#245A8F;border-bottom:1px solid #A9CBEA}.prose a:hover{border-color:#245A8F}
.prose ul,.prose ol{margin:0 0 24px;padding-left:22px;color:#22344D}.prose li{margin:6px 0}
.prose img{width:100%;border-radius:16px;margin:12px 0 28px}
.prose table{width:100%;border-collapse:collapse;margin:8px 0 28px;font-size:15px;background:#fff;border-radius:14px;overflow:hidden;box-shadow:0 0 0 1px #DCE6F0}
.prose th{background:#0A1A33;color:#fff;text-align:left;font-weight:600;padding:12px 14px}.prose td{padding:12px 14px;border-top:1px solid #E6EDF4;vertical-align:top}
.prose tr:hover td{background:#F0F5FA}.tbl{overflow-x:auto}
.prose em{color:#4A5D78}
.related{background:#fff;padding:90px 0 100px;border-top:1px solid #DCE6F0}.related h2{margin:0 0 36px;font-size:44px}
@media(max-width:960px){.art-wrap{grid-template-columns:minmax(0,1fr);padding-top:150px}.toc{display:none}}
@media(max-width:860px){.hdr nav{display:none}.hdr img{height:18px}.hdr .wrap{gap:14px}.feat{grid-template-columns:1fr}.cover div{margin-bottom:-80px}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""


def header(prefix, active=''):
    return f'''<header class="hdr"><div class="wrap"><a href="{prefix}index.html" aria-label="Worthmont home"><img src="{prefix}assets/logo.png" alt="Worthmont"></a>
<nav aria-label="Main"><a href="{prefix}index.html#filter">How we choose</a><a href="{prefix}index.html#strategies">Strategies</a><a href="{prefix}index.html#services">Services</a><a href="{prefix}index.html#team">Team</a><a class="on" href="{prefix}insights/index.html">Insights</a><a href="{prefix}faq/">FAQ</a></nav>
<a class="btn" href="{prefix}index.html#contact">Book a strategy call</a></div></header>'''


def footer():
    return '''<section class="band"><div class="wrap"><h2 class="serif rv">What do you need your capital to <em>achieve?</em></h2><p class="rv">A 30-minute strategy call. No project pitches. Your goals, your options and an honest read of the market.</p><a class="btn rv" href="../index.html#contact" style="padding:17px 32px;font-size:15px">Book a strategy call</a></div></section>
<footer class="ftr"><div class="wrap"><span>© Worthmont · 2102, Westburry Tower 1, Business Bay, Dubai</span><span><a href="tel:+971569307073">+971 56 930 7073</a> · <a href="mailto:info@worthmont.com">info@worthmont.com</a></span></div></footer>'''


def IMG(p):
    u=p['image']
    return u if u.startswith('http') else '../'+u
def ABS(p):
    u=p['image']
    return u if u.startswith('http') else 'https://www.worthmont.com/'+u
def page(title, desc, body, extra_js='', og_image=''):
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title><meta name="description" content="{E(desc)}">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}">{f'<meta property="og:image" content="{E(og_image)}">' if og_image else ''}
{FONTS}<link rel="icon" href="../assets/favicon.svg" type="image/svg+xml"><meta property="og:type" content="article"><meta property="og:site_name" content="Worthmont"><meta name="twitter:card" content="summary_large_image"><link rel="stylesheet" href="../assets/insights.css"></head>
<body>{body}{extra_js}</body></html>'''


def card(p, cls='card rv'):
    ext = not p['local']
    tgt = ' target="_blank" rel="noopener"' if ext else ''
    return f'''<a class="{cls}" data-cat="{E(p['category'])}" href="{E(href(p))}"{tgt}><div class="im"><img src="{E(IMG(p))}" alt="" loading="lazy"></div>
<p class="meta">{E(p['category'])} · {E(p['read'])}</p><h3 class="serif">{E(p['title'])}</h3><p>{E(p['excerpt'])}</p>{'<span class="ext">Opens on our current site ↗</span>' if ext else ''}</a>'''


def build_hub(posts):
    f = posts[0]
    cats = []
    for p in posts:
        if p['category'] not in cats:
            cats.append(p['category'])
    chips = '<button class="on" data-f="*">All</button>' + ''.join(f'<button data-f="{E(c)}">{E(c)}</button>' for c in cats)
    tgt = '' if f['local'] else ' target="_blank" rel="noopener"'
    body = f'''{header('../')}
<section class="hero"><div class="wrap"><p class="k">Insights</p><h1 class="serif">Read the market <em>clearly.</em></h1>
<p class="l">Plain-English guides for international investors on Dubai and Abu Dhabi real estate: protection, tax, residency, returns and exits.</p>
<a class="feat" href="{E(href(f))}"{tgt}><div class="im"><img src="{E(IMG(f))}" alt=""></div><div><p class="meta">Latest · {E(f['category'])} · {E(f['read'])}</p><h2 class="serif">{E(f['title'])}</h2><p class="x">{E(f['excerpt'])}</p><span class="more">Read the article</span></div></a></div></section>
<main class="wrap"><div class="chips" role="group" aria-label="Filter by topic">{chips}</div>
<div class="grid">{''.join(card(p) for p in posts[1:])}</div></main>
{footer()}'''
    js = '''<script>
document.querySelectorAll('.chips button').forEach(function(b){b.addEventListener('click',function(){document.querySelectorAll('.chips button').forEach(function(x){x.classList.toggle('on',x===b)});var f=b.dataset.f;document.querySelectorAll('.grid .card').forEach(function(c){c.style.display=(f==='*'||c.dataset.cat===f)?'':'none'});});});
</script>'''
    open(os.path.join(OUT, 'index.html'), 'w').write(page('Insights | Worthmont: Dubai real estate guides for international investors', 'Plain-English guides on Dubai and Abu Dhabi real estate for international investors.', body, js))


def slugify(t):
    return re.sub(r'[^a-z0-9]+', '-', t.lower()).strip('-')


def build_article(p, posts):
    md = markdown.Markdown(extensions=['tables'])
    content = md.convert(p['body'])
    content = content.replace('<table>', '<div class="tbl"><table>').replace('</table>', '</table></div>')
    local = {q['slug'] for q in posts if q['local']}
    def fixlink(m):
        url, text = m.group(1), m.group(2)
        mm = re.match(r'https?://(?:www\.)?worthmont\.com(/.*)?$', url)
        if mm:
            path = (mm.group(1) or '/').rstrip('/')
            if path.startswith('/post/') and path[6:] in local:
                return f'<a href="{path[6:]}.html">{text}</a>'
            if path in ('', '/blog', '/insights'):
                return f'<a href="index.html">{text}</a>' if path else text
            return text
        if url.startswith('http'):
            return f'<a href="{url}" target="_blank" rel="noopener">{text}</a>'
        return m.group(0)
    content = re.sub(r'<a href="([^"]+)">(.*?)</a>', fixlink, content)
    heads = []
    def addid(m):
        t = re.sub('<[^>]+>', '', m.group(2))
        i = slugify(t)
        heads.append((i, t))
        return f'<{m.group(1)} id="{i}">{m.group(2)}</{m.group(1)}>'
    content = re.sub(r'<(h[23])>(.*?)</\1>', addid, content)
    toc = ''.join(f'<a href="#{i}">{t}</a>' for i, t in heads)
    rel = [q for q in posts if q['slug'] != p['slug']][:3]
    ld = {"@context": "https://schema.org", "@type": "Article", "headline": p['title'], "datePublished": p['date'], "image": ABS(p), "author": {"@type": "Organization", "name": "Worthmont"}, "publisher": {"@type": "Organization", "name": "Worthmont"}}
    body = f'''<div class="prog" aria-hidden="true"></div>{header('../')}
<section class="art-hero"><div class="wrap"><a class="back" href="index.html">← All insights</a>
<h1 class="serif">{E(p['title'])}</h1><div class="sub"><span class="meta">{E(p['category'])}</span><span>{E(p['date_label'])}</span><span>·</span><span>{E(p['read'])}</span></div></div>
<div class="cover"><div><img src="{E(IMG(p))}" alt=""></div></div></section>
<div class="art-wrap"><aside class="toc" aria-label="On this page"><p>ON THIS PAGE</p>{toc}</aside><article class="prose">{content}</article></div>
<section class="related"><div class="wrap"><h2 class="serif">Keep reading</h2><div class="grid" style="padding-bottom:0">{''.join(card(q) for q in rel)}</div></div></section>
{footer()}<script type="application/ld+json">{json.dumps(ld)}</script>'''
    js = '''<script>
(function(){var bar=document.querySelector('.prog'),art=document.querySelector('.prose'),links=[].slice.call(document.querySelectorAll('.toc a')),hs=links.map(function(a){return document.getElementById(a.getAttribute('href').slice(1))});
function u(){var r=art.getBoundingClientRect(),t=art.offsetHeight-innerHeight;bar.style.transform='scaleX('+Math.min(1,Math.max(0,-r.top/(t>0?t:1)))+')';var cur=-1;hs.forEach(function(h,i){if(h&&h.getBoundingClientRect().top<140)cur=i});links.forEach(function(a,i){a.classList.toggle('on',i===cur)});}
addEventListener('scroll',u,{passive:true});u();})();
</script>'''
    open(os.path.join(OUT, p['slug'] + '.html'), 'w').write(page(p['title'] + ' | Worthmont Insights', p['excerpt'], body, js, ABS(p)))


if __name__ == '__main__':
    posts = load_posts()
    os.makedirs(os.path.join(ROOT, 'site', 'assets'), exist_ok=True)
    open(os.path.join(ROOT, 'site', 'assets', 'insights.css'), 'w').write(CSS.strip())
    build_hub(posts)
    for p in posts:
        if p['local']:
            build_article(p, posts)
    base='https://www.worthmont.com/'
    urls=[base]+[base+'insights/']+[base+'insights/'+p['slug']+'.html' for p in posts if p['local']]
    open(os.path.join(ROOT,'site','sitemap.xml'),'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join('<url><loc>'+u+'</loc></url>\n' for u in urls)+'</urlset>\n')
    open(os.path.join(ROOT,'site','robots.txt'),'w').write('User-agent: *\nAllow: /\nDisallow: /index-signal.html\nSitemap: '+base+'sitemap.xml\n')
    body404=header('')+'<section class="hero" style="min-height:70vh;display:flex;align-items:center"><div class="wrap"><p class="k">Page not found</p><h1 class="serif">This page has <em>moved.</em></h1><p class="l">The page you were looking for isn\'t here. Start from the homepage or browse our insights.</p><p style="margin-top:28px;display:flex;gap:12px;flex-wrap:wrap"><a class="btn" href="index.html">Go to homepage</a><a class="btn" href="insights/index.html" style="background:transparent;color:#fff;border:1px solid rgba(214,230,245,.5)">Read insights</a></p></div></section>'
    open(os.path.join(ROOT,'site','404.html'),'w').write(page('Page not found | Worthmont','Page not found.',body404).replace('../assets/','assets/'))
    print('insights built:', len(posts), 'posts,', sum(p['local'] for p in posts), 'local pages')
