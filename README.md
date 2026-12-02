<div align="right">

**[English](README.md)** · [简体中文](README.zh-CN.md)

</div>

# wechat-longform-article

A pipeline for WeChat long reads — research to original article to formatted HTML.

<sub>HTML · ready to publish</sub>

---

## The workflow

WeChat articles go through three stages before they publish:

```
research → write the original piece → render to styled HTML
```

Keeping those as separate steps means the writing and the layout are not tangled. You draft the article as text, then drop it into the template that renders mobile-friendly HTML for the WeChat editor.

## What the template handles

- **Mobile-first layout** — paragraphs, blockquotes and heading hierarchy tuned for narrow reading
- **Paste-ready** — the rendered HTML pastes into the WeChat editor cleanly, without re-styling
- **Single page** — `template.html` holds the layout, so a new article means changing the content, not the template

## Artwork policy

- **Real photos ≥ 3/4 (the bulk of all images)**: people, news scenes, keynotes, products and interfaces, report covers — sourced via image search; every piece covers all four kinds. Captions describe the scene only — no credit lines or outlet names.
- **AI concept images ≤ 1/4 (at least 4, capped at 4–6 for short pieces)**: only for what a photo cannot show — boundaries, radii, permission layers, timelines; saturated palette, no text.
- **Alternate the two**: one image per 250–400 characters; ≥24 images under 10k characters (30+ recommended), ≥40 for 20k–45k pieces (50+ recommended); at least 3 per chapter, 2 of them real.
- **A separate cover for every article**: deliver one usable JPEG/PNG cover alongside the HTML, in addition to the body images. Keep it natural, credible, relevant and quietly engaging; avoid obvious AI gloss, fabricated scenes and sensational clickbait effects. An embedded image alone does not count as delivery.
- Details in `references/images.md`.

## Voice rules

- **No word count in the header**: the meta line keeps only the byline and the date.
- **No recap framing**: never write "two short videos said…" or "the blogger said…"; the lead must be the author's own judgement. Do not add a public source/reference list or pile up outlet attributions in the text. Keep URLs, dates and fact checks in internal research notes; brief attribution to an official announcement, official news or primary institutional data is acceptable when needed.
- **Pre-delivery review**: render at a 390–430px mobile viewport and check every screen, then run the five readability questions (conflict in the title, a personal opening observation, hook in the first three screens, a pause on every screen, a quotable closing line).

## Layout

```
template.html       the layout template
相关文件             see README history / folder
```

## License

MIT