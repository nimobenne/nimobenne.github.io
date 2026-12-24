# Nimo Benne Portfolio

Static personal portfolio site hosted at https://nimobenne.github.io/. The page and its assets live at the repository root. GitHub Pages deploys the site from this repository.

## Check and vital flows

Run `python scripts/check.py`.

Run it before every deploy.

Vital flows:
1. Page loads.
2. widget.js loads and the chat opens.
3. Mailto and resume links resolve.

## Content rules

- No company data and no screenshots of live things. Project pictures are own print-style images in `images/projects/`.
- The top text stays high level: edge computing, AI and go-to-market. Details are for a call.
- The four answers have fixed ids (`projects`, `sell`, `jobs`, `story`). The chat links to them.
- After a text change: `npm run site:sync -- nimo` in WidgetAI, then commit and push there.
- Testing the live chat: open the page with `?widgetai-test=1`, so the question stays out of the log.

## Next up

- NewsDigest opens a page titled "CBC Worker News Digest": rename it or drop it.
- Take "the company" and its internal workflows out of the public write-ups in `nimobenne/portfolio`.
- The chat misses "What was his job before pro volleyball?" (Securicore).
- Look at the site on a real phone and in Safari.
