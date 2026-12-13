<div align="right">

**[English](README.md)** · [简体中文](README.zh-CN.md)

</div>

# wechat-longform-article

Original skill design: YGtemple

> **Delivery first:** open the one final HTML in a browser, use **Ctrl+A → Ctrl+C**, paste into the target WeChat account's editor, and save a draft. This is the delivery goal; image persistence and layout must pass the real WeChat checks below.

A pipeline for WeChat long reads — research to original article to formatted HTML.

<sub>One HTML · native-copy delivery · WeChat save verification required</sub>

---

## The workflow

WeChat articles go through these stages before delivery:

```
research → write the original piece → verify persistent body-image URLs → render to styled HTML → verify the saved WeChat draft
```

Keeping research, writing and layout separate lets the content set the pace. Default to **2000–30000** body units (Chinese characters + English words + digit strings), with the user's requested length taking priority. Write until the subject is clear; do not set an intermediate target or pad a piece to make it long. Choose sections, opening, ending, images and components for the content, without fixed chapter counts or story quotas.

## Copy and save acceptance

- **One final HTML by default.** A cover can be prepared internally; deliver a separate cover or other files only when explicitly requested. ZIPs and replacing images one by one are not the default remedy.
- **Resolve images before HTML assembly.** With authorized access, use WeChat's official body-image upload or the target editor's upload/transfer to obtain persistent body-media URLs that do not depend on a Cookie, access token or signature expiry. Download the returned image bytes, verify the real image format, complete decoding and intended picture, and record actual dimensions and SHA-256 before assembling the HTML. Temporary-material download URLs are not body-media URLs; never embed credentials or `access_token` in the HTML.
- **Unsupported promises are forbidden.** Base64/data URIs, local relative paths, `file:`/`blob:` URLs, temporary generation hosts and unverified external hotlinks cannot be promised to survive a WeChat save. HTTP 200, local rendering and simulated clipboard paste do not establish external success.
- **Run the real acceptance flow.** Open the final file and copy its rendered content natively with Ctrl+A → Ctrl+C → paste into the target account → save a draft → close and reopen it → inspect the saved draft on desktop and a physical phone. Compare every image's count, picture and order, check for failed placeholders, and verify body layout on both devices. Only this completed flow supports a verified copy-and-save claim; no unconditional “ready to publish” or lossless-image promise.
- **State missing access once, early.** If backend/API authorization is absent, say so before dependent work. After local checks, report “locally verified; WeChat paste and save pending verification.” Keep the single-HTML delivery and do not claim external success. Do not automatically publish or send previews to other people.

## What the template handles

- **Mobile-first layout** — paragraphs, blockquotes and heading hierarchy tuned for narrow reading; confirm the saved draft on desktop and a physical phone.
- **Native-copy workflow** — use the rendered HTML in the target editor, then verify its saved result; inline styling alone does not establish compatibility.
- **Single page** — [template.html](template.html) holds the layout, so a new article means changing the content, not the template.

## Artwork policy

- **Content decides the images.** Prefer relevant real photos, product/interface captures and primary-source visuals; where suitable real material exists, use real images for ≥3/4 of the body images. There is no required mix of photo categories. AI concept images are optional (zero is fine) and used only when needed; never fabricate a reported scene, experiment or usage result. There is no minimum image count, per-chapter count or compulsory alternation. The 250–400-character interval is a pacing reference only when a matching image helps the adjacent text; do not insert an image every two paragraphs.
- **Verify the relationship for every image.** Internally record its insertion anchor, adjacent argument, visible evidence and how that evidence supports the argument. Replace or remove an image that does not fit; a caption must not invent a bridge. Reading the author's GitHub verifies their experience and does not create a screenshot checklist. A project screenshot belongs only beside text discussing the same project's specific visible feature.
- **Keep captions concrete.** Explain the picture and its specific relationship to the adjacent text. Do not add labels such as “AICost,” “GPT-image-2,” “AI生成,” “由某模型平台生成,” “不代表真人实验或使用效果,” or “示意图仅供参考,” equivalent model/platform labels, or reworded generic disclaimers. Keep sources, authorization, generation parameters, byte SHA-256 and dimensions in internal records. Handle legally required attribution minimally and separately; prefer replacing an image whose license is incompatible over adding per-image source/disclaimer lines the user did not request.
- See the [image reference](wechat-longform-article-github/wechat-longform-article/references/images.md); the copy/save acceptance above applies to every body image.

## Voice rules

- **Author-only header metadata**: the line below the title lists only the author; do not show publication dates, times or word counts. Event dates in the body and internal research timestamps remain allowed. Keep the established Chinese-character + English-word + digit-string fields, and report net body count separately, excluding captions; do not add captions to reach a length requirement or claim exact agreement with Word/WPS.
- **Research and fact checking remain required**: collect and cross-check material across platforms, verify numbers, dates, names and quotations, and retain sources, dates and URLs internally. Do not invent experiences. Let the author's judgement and explanation lead; first person, a scene-setting opening or a story in every chapter is not mandatory.
- **No recap framing**: never write "two short videos said…" or "the blogger said…"; the lead should carry the author's own judgement or observation. Do not add a public source/reference list or pile up outlet attributions in the text. Brief attribution to an official announcement, official news or primary institutional data is acceptable when needed.
- **Pre-delivery review**: render at a 390–430px mobile viewport and check every screen. Use the five readability questions as prompts (a clear title, a useful opening, a reason to keep reading in the first screens, readable pacing, an ending that serves the piece), without requiring a fixed opening or closing formula. Run the packaged `word_count.py`, `scan_ai_traces.py` and `check_delivery.py` checks. The delivery check examines image sources, risky captions and placeholders only; static results do not prove WeChat persistence. Complete the real copy/save acceptance separately.

## Layout

```
template.html       the layout template
相关文件             see README history / folder
```

For installation and script commands, see the [packaged README](wechat-longform-article-github/README.md). The loadable skill is the [wechat-longform-article-github/wechat-longform-article directory](wechat-longform-article-github/wechat-longform-article/), whose root contains `SKILL.md`; cloning this wrapper repository directly into a skills directory does not install that nested skill.

## License

MIT