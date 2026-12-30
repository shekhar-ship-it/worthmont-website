"""One header for the FAQ and Insights pages, matching the home page header (src/Main.dc.html)."""

CSS = """
.wmh{position:fixed;top:0;left:0;right:0;z-index:70;background:linear-gradient(rgba(7,19,38,.75),rgba(7,19,38,0));-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);transition:background .3s;font-family:Inter,Arial,sans-serif;color:#E8F0F8}
.wmh.s{background:rgba(7,19,38,.9)}
.wmh-in{max-width:1360px;margin:0 auto;padding:18px 24px;display:flex;align-items:center;justify-content:space-between;gap:24px;box-sizing:border-box}
.wmh-logo{display:flex;align-items:center}.wmh-logo img{height:26px;width:auto;display:block;filter:brightness(0) invert(1)}
.wmh nav{display:flex;align-items:center;gap:34px;font-size:14px;letter-spacing:.04em;line-height:1.6}
.wmh nav a{color:#E8F0F8;text-decoration:none;border:0;padding:0}.wmh nav a:hover{color:#fff}
.wmh-btn{color:#0A1A33!important;text-decoration:none;padding:12px 22px;border-radius:999px;font-size:14px;font-weight:600;line-height:1.6;background:linear-gradient(#FFFFFF,#FFFFFF) no-repeat left/0% 100%,#D6E6F5;transition:background-size .45s cubic-bezier(.7,0,.2,1),transform .3s}
.wmh-btn:hover{background-size:100% 100%;transform:translateY(-2px)}
.wmh .faqlink{position:relative;overflow:hidden;display:inline-flex;align-items:center;padding:6px 14px;margin:-6px 0;border:1px solid rgba(214,230,245,.35);border-radius:999px;color:#fff;font-weight:600;letter-spacing:.06em;font-size:13px;background:rgba(214,230,245,.06);line-height:1.6;text-decoration:none}
.wmh .faqlink.on{background:rgba(214,230,245,.16);border-color:rgba(214,230,245,.6)}
.wmh .faqlink:after{content:"";position:absolute;top:0;bottom:0;left:-60%;width:50%;background:linear-gradient(100deg,transparent,rgba(255,255,255,.55),transparent);transform:skewX(-20deg);opacity:0;pointer-events:none}
.wmh .faqlink.shine{border-color:rgba(214,230,245,.75);box-shadow:0 0 18px rgba(150,190,235,.35);transition:border-color .6s,box-shadow .6s}
.wmh .faqlink.shine:after{animation:wmhsh 1.5s ease-in-out}
@keyframes wmhsh{0%{left:-60%;opacity:1}100%{left:130%;opacity:1}}
.wmh .mfaq{display:none}
@media(max-width:860px){.wmh nav,.wmh-btn{display:none}.wmh .mfaq{display:inline-flex;margin:0 0 0 auto;padding:7px 14px;font-size:12px}}
@media(max-width:1180px) and (min-width:861px){.wmh nav{gap:22px!important}.wmh nav>a:nth-child(1),.wmh nav>a:nth-child(4){display:none}}@media(max-width:1020px) and (min-width:861px){.wmh nav>a:nth-child(3){display:none}.wmh nav{gap:18px!important}}
@media(prefers-reduced-motion:reduce){.wmh .faqlink.shine:after{animation:none}}
"""

JS = """<script>(function(){var h=document.querySelector('.wmh');function sc(){h.classList.toggle('s',scrollY>40)}addEventListener('scroll',sc,{passive:true});sc();
var io=new IntersectionObserver(function(es){es.forEach(function(e){if(e.isIntersecting&&e.target.offsetParent){var el=e.target;io.unobserve(el);setTimeout(function(){el.classList.add('shine');setTimeout(function(){el.classList.remove('shine')},1700)},900)}})});
document.querySelectorAll('.wmh .faqlink').forEach(function(l){io.observe(l)})})();</script>"""


def header(prefix, active=''):
    """prefix: path back to the site root, e.g. '../'. active: 'faq' or 'insights'."""
    faq = f'{prefix}faq/'
    on = ' on' if active == 'faq' else ''
    cur = ' aria-current="page"'
    return f'''<style>{CSS.strip()}</style>
<header class="wmh"><div class="wmh-in">
<a class="wmh-logo" href="{prefix}index.html" aria-label="Worthmont home"><img src="{prefix}assets/logo.png" alt="Worthmont"></a>
<nav aria-label="Main"><a href="{prefix}index.html#filter">How we choose</a><a href="{prefix}index.html#strategies">Strategies</a><a href="{prefix}index.html#services">Services</a><a href="{prefix}index.html#team">Team</a><a href="{prefix}insights/index.html"{cur if active=='insights' else ''}>Insights</a><a href="{prefix}project-tracker/"{cur if active=='tracker' else ''}>Project Tracker</a><a class="faqlink{on}" href="{faq}"{cur if active=='faq' else ''}>FAQ</a></nav>
<a class="faqlink mfaq{on}" href="{faq}">FAQ</a>
<a class="wmh-btn" href="{prefix}index.html#contact">Book a strategy call</a>
</div></header>
{JS}'''
