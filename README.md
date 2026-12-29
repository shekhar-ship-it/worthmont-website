# Worthmont website

Open `site/index.html` in Chrome or Safari to view the site. Everything in `site/` is what gets hosted.

There are two versions of the homepage's first screen:

- `site/index.html`, Version A: the Lens (move the cursor to cut through the noise).
- `site/index-signal.html`, Version B: Noise to Signal (an opening sequence that plays once per visit; use Replay intro to watch it again).

Everything below the first screen is identical. Pick one before launch and it becomes `index.html`.

## What's in here

- `site/` is the finished website: the homepage (`index.html`), the Insights hub (`insights/index.html`), one page per article, and shared styles in `assets/`.
- `content/insights/` holds the articles, one text file per post. The top block (between the `---` lines) is the title, date, read time, category, image and summary. The text below it is the article.
- `src/` holds the homepage design: `Main.dc.html` (sections, copy, team, strategies), `hero_lens.html` (Version A first screen) and `hero_signal.html` (Version B first screen).
- `build.sh` rebuilds everything in `site/` from `content/` and `src/`.

## Adding or editing an article

1. Add a new file to `content/insights/`, named after the article's web address (for example `dubai-service-charges-explained.md`), with the same top block as the others.
2. Write the article below the top block. `###` starts a section heading, `**text**` is bold, `- ` starts a bullet, and tables use `|` columns.
3. Run `./build.sh`. The hub, the homepage's latest three articles and the article page all update.

An article with only the top block and an `external:` link shows on the hub but opens the article on the current site. Eleven articles are set up this way until their full text is moved over.

## Before going live

- Host the photos yourselves. They currently load from Wix, so any change there would break them.
- Connect "Book a strategy call" to your booking tool.

## Image credits
- Hero: Downtown Dubai at night (image supplied by Worthmont; confirm usage rights before launch).
- Insights covers (all Unsplash License, free for commercial use): Unsplash photo IDs y8eSkP1I5s8, Fr6zexbmjmc, _3UHVFmKRD8, RFEk2WJWmG8, xWHZPHuGrCA, BQ3kkv_YVNA, XZSEqNQa120, 6Xg267sypu8, GrM3kKeH6zU, cxtmm36ItkQ, xVhRYQWwgZ0, TqouW9u0qmk, R2ujk2RgzgQ, UDsO83Ts6tQ (unsplash.com/photos/<id>). Stored in assets/insights/ with a light navy brand grade.
