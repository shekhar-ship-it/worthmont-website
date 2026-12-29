"""Loads Worthmont Insights articles from content/insights/*.md (front matter + Markdown body)."""
import os, re, datetime

CONTENT = os.path.join(os.path.dirname(__file__), 'content', 'insights')


def load_posts():
    posts = []
    for f in sorted(os.listdir(CONTENT)):
        if not f.endswith('.md'):
            continue
        raw = open(os.path.join(CONTENT, f), encoding='utf-8').read()
        m = re.match(r'^---\n(.*?)\n---\n?(.*)$', raw, re.S)
        meta, body = {}, raw
        if m:
            for line in m.group(1).splitlines():
                if ':' in line:
                    k, v = line.split(':', 1)
                    meta[k.strip()] = v.strip()
            body = m.group(2).strip()
        meta['slug'] = f[:-3]
        meta['body'] = body
        meta['local'] = bool(body)
        d = datetime.date.fromisoformat(meta['date'])
        meta['date_label'] = d.strftime('%-d %b %Y')
        posts.append(meta)
    posts.sort(key=lambda p: p['date'], reverse=True)
    return posts


def href(post, prefix=''):
    """Link to the article: the local page when its text is here, else the live article."""
    return f"{prefix}{post['slug']}.html" if post['local'] else post['external']
