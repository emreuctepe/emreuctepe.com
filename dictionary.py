#!/usr/bin/env python3
"""dictionary/words.md -> [en/|ja/]dictionary/index.html + .../<kelime>/index.html

Tek kaynak words.md. Bicimi:

    # kelime

    aciklama; bos satirla birden fazla paragraf olabilir, *italik* calisir

    en: ingilizce aciklama
    ja: japonca aciklama

    > alinti, satir satir
    — kaynak (istege bagli)

Furigana: {漢字|かんじ}. Alintida da aciklamada da calisir.

Cevirisi olmayan aciklama o dilde Turkce gorunur. Kelime ve alintilar cevrilmez.
Alinti istenen sayida, hic de olmayabilir. Kelimeler dosyadaki sirayla dizilir ve
numaralanir; numaralar kaymasin diye yeni kelimeyi sona ekle. Uretilen html'leri elle duzenleme.
build.py bunu kendiliginden calistirir; tek basina da calisir (sitemap haric).
"""

import html as H
import json
import os
import re
import shutil
import sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.abspath(__file__))
WORDS = os.path.join(ROOT, "dictionary", "words.md")
SITE = "https://emreuctepe.com"
# Sayfa gecisi:
#   "site"  ana sayfadaki seritli, rastgele renkli glitch (js/dictionary-glitch.js)
#   "fast"  tek renkli, 0.16 sn'lik glitch (css/dictionary-glitch.css)
#   "soft"  glitch yok; kelime yumusakca buyuyup baslik olur
TRANSITION = "site"
TRANSITION_TAGS = {
    "site": '\n  <script src="/js/dictionary-glitch.js"></script>',
    "fast": '\n  <link rel="stylesheet" href="/css/dictionary-glitch.css">',
    "soft": "",
}
SOURCE_LANG = "tr"
TEXT = {
    "tr": {
        "label": "TR",
        "title": "sözlük",
        "intro": "burası bir kaynak değil, zaman içinde denk geldiğim kelimelerin olduğu bir yer",
        "name": "emre üçtepe",
    },
    "en": {
        "label": "EN",
        "title": "dictionary",
        "intro": "this is not a reference, just a place for the words i have come across over time",
        "name": "emre üçtepe",
    },
    "ja": {
        "label": "日本語",
        "title": "辞書",
        "intro": "ここは資料ではなく、時とともに出会った言葉を集めた場所です",
        "name": "ヱムレ・ウチュテペ",
    },
}

PAGE = """<!DOCTYPE html>
<html lang="{lang}">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <meta name="description" content="{desc}">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{desc}">
  <meta property="og:url" content="{url}">
  <link rel="canonical" href="{url}">
{alternates}
  <link rel="stylesheet" href="/css/fonts.css">
  <link rel="stylesheet" href="/css/dictionary.css">{transition}
  <link rel="icon" type="image/svg+xml" href="/images/favicon.svg">
  <script src="/js/color.js"></script>
  <script src="/js/random-link-color.js"></script>
</head>
<body class="{kind}">
  <main>
{body}
  </main>
  <nav>
    <div class="links">{nav}</div>
    <div class="langs">{langs}</div>
  </nav>
  <script data-goatcounter="https://emreuctepe.goatcounter.com/count"
          async src="https://gc.zgo.at/count.js"></script>
</body>
</html>
"""


def lower(text):
    """Turkce kucuk harf: str.lower() I'yi i yapar, İ'yi iki karaktere boler."""
    return text.replace("I", "ı").replace("İ", "i").lower()


def slugify(word):
    word = word.translate(str.maketrans("çğıöşüâîû", "cgiosuaiu"))
    return re.sub(r"[^\w]+", "-", word).strip("-")


def parse(text):
    entries, slugs = [], set()
    for chunk in re.split(r"^# +", text, flags=re.M)[1:]:
        head, _, rest = chunk.partition("\n")
        entry = {"word": lower(head.strip()), "paras": {l: [] for l in TEXT}, "quotes": []}
        entry["slug"] = slugify(entry["word"])
        for block in re.split(r"\n\s*\n", rest.strip()):
            lines = [l.strip() for l in block.splitlines() if l.strip()]
            if not lines:
                continue
            if lines[0].startswith(">"):
                said = [l[1:].strip() for l in lines if l.startswith(">")]
                source = " ".join(l.lstrip("—- ") for l in lines if not l.startswith(">"))
                entry["quotes"].append((said, source))
            else:
                # Dil onekleri ayni blokta alt alta ya da ayri bloklarda olabilir
                lang = SOURCE_LANG
                parts = {}
                for line in lines:
                    m = re.match(r"(%s):\s*(.*)" % "|".join(TEXT), line)
                    if m:
                        lang, line = m.groups()
                    parts.setdefault(lang, []).append(line)
                for l, chunk_lines in parts.items():
                    entry["paras"][l].append(" ".join(chunk_lines))
        if not entry["slug"] or not entry["paras"][SOURCE_LANG]:
            sys.exit("words.md: '%s' kelimesinin adi ya da aciklamasi eksik." % entry["word"])
        if entry["slug"] in slugs:
            sys.exit("words.md: '%s' adresi iki kez kullaniliyor." % entry["slug"])
        slugs.add(entry["slug"])
        entries.append(entry)
    # Numara words.md'deki siradir: yeni kelime sona eklendikce eskiler degismez
    for number, entry in enumerate(entries, 1):
        entry["number"] = number
    return entries


# {漢字|かんじ}; Japonca klavyeden gelen tam genislikli ｛｜｝ de olur
FURIGANA = re.compile(r"[{｛]([^{}｛｝|｜]+)[|｜]([^{}｛｝|｜]+)[}｝]")


def without_furigana(text):
    return FURIGANA.sub(r"\1", text)


def inline(text):
    text = re.sub(r"\*(.+?)\*", r"<em>\1</em>", H.escape(text, quote=False))
    # rp: ruby desteklemeyen yerde okunus parantez icinde gorunur
    return FURIGANA.sub(r"<ruby>\1<rp>(</rp><rt>\2</rt><rp>)</rp></ruby>", text)


def meaning(entry, lang):
    """(paragraflar, lang ozniteligi); ceviri yoksa Turkcesi, dili isaretlenerek."""
    if entry["paras"][lang]:
        return entry["paras"][lang], ""
    return entry["paras"][SOURCE_LANG], ' lang="%s"' % SOURCE_LANG


def render(entry, lang):
    paras, attr = meaning(entry, lang)
    out = ['    <p class="num">%d</p>' % entry["number"]]
    out += ['    <h1 style="--len: %d; view-transition-name: w-%s">%s</h1>'
            % (len(entry["word"]), entry["slug"], H.escape(entry["word"]))]
    out.append('    <div class="meaning"%s>' % attr)
    out += ["      <p>%s</p>" % inline(p) for p in paras]
    out.append("    </div>")
    for said, source in entry["quotes"]:
        # Kana varsa Japonca isaretle: kanji dogru bolgesel bicimle cizilsin
        said_lang = ' lang="ja"' if re.search("[\u3040-\u30ff]", "".join(said)) else ""
        out += ["    <figure>", "      <blockquote%s>%s</blockquote>" % (said_lang, "<br>".join(map(inline, said)))]
        if source:
            out.append("      <figcaption>%s</figcaption>" % inline(source))
        out.append("    </figure>")
    return "\n".join(out)


def path(lang, slug=""):
    """Sayfanin site icindeki adresi: /dictionary/ilim/, /en/dictionary/ilim/ ..."""
    prefix = "" if lang == SOURCE_LANG else "/" + lang
    return "%s/dictionary/%s" % (prefix, quote(slug) + "/" if slug else "")


def folder(lang, slug=""):
    return os.path.join(ROOT, "" if lang == SOURCE_LANG else lang, "dictionary", slug)


def link(entry, lang, rel):
    return '<a href="%s" rel="%s">%s</a>' % (path(lang, entry["slug"]), rel, H.escape(entry["word"]))


def write(lang, slug, **fields):
    """Sayfayi yazar; dil degistirici ve hreflang her sayfada ayni kelimeyi gosterir."""
    alternates = ['  <link rel="alternate" hreflang="%s" href="%s%s">' % (l, SITE, path(l, slug)) for l in TEXT]
    alternates.append('  <link rel="alternate" hreflang="x-default" href="%s%s">' % (SITE, path(SOURCE_LANG, slug)))
    # Secilen dil ana sayfada da gecerli olsun (js/i18n.js ayni anahtari okur)
    langs = " · ".join(
        '<a href="%s" hreflang="%s" lang="%s"%s onclick="try{localStorage.setItem(\'lang\',\'%s\')}catch(_){}">%s</a>'
        % (path(l, slug), l, l, ' aria-current="true"' if l == lang else "", l, TEXT[l]["label"]) for l in TEXT)
    os.makedirs(folder(lang, slug), exist_ok=True)
    with open(os.path.join(folder(lang, slug), "index.html"), "w", encoding="utf-8") as f:
        f.write(PAGE.format(transition=TRANSITION_TAGS[TRANSITION], lang=lang, url=SITE + path(lang, slug),
                            alternates="\n".join(alternates), langs=langs, **fields))


def build():
    """Sayfalari uretir; sitemap icin her sayfanin {dil: (adres, depo yolu)} esini dondurur."""
    with open(WORDS, encoding="utf-8") as f:
        entries = parse(f.read())
    slugs = {e["slug"] for e in entries}

    # Ana sayfadaki "gunun kelimesi" baloncugu (js/word-of-day.js) bunu okur
    with open(os.path.join(folder(SOURCE_LANG), "words.json"), "w", encoding="utf-8") as f:
        json.dump([[e["slug"], e["word"]] for e in entries], f, ensure_ascii=False)
        f.write("\n")

    for lang, text in TEXT.items():
        # words.md'den cikarilan kelimenin eski sayfasi yayinda kalmasin
        base = folder(lang)
        for name in os.listdir(base) if os.path.isdir(base) else []:
            old = os.path.join(base, name)
            if os.path.isdir(old) and name not in slugs and os.listdir(old) == ["index.html"]:
                shutil.rmtree(old)

        items = []
        for e in entries:
            paras, attr = meaning(e, lang)
            items.append(
                '      <li><a href="%s"><span class="num">%d</span> '
                '<span class="term" style="view-transition-name: w-%s">%s</span> '
                '<span class="gloss"%s>%s</span></a></li>'
                % (path(lang, e["slug"]), e["number"], e["slug"], H.escape(e["word"]), attr, inline(without_furigana(paras[0]))))
        home = "/" if lang == SOURCE_LANG else "/%s/" % lang
        write(lang, "", kind="index", title="%s — %s" % (text["title"], "Emre Üçtepe" if lang != "ja" else text["name"]),
              desc=H.escape(text["intro"]),
              body='    <h1>%s</h1>\n    <p class="intro">%s</p>\n    <ul>\n%s\n    </ul>'
                   % (text["title"], text["intro"], "\n".join(items)),
              nav='<a href="%s">%s</a>' % (home, text["name"]))

        for i, e in enumerate(entries):
            nav = '<a href="%s">%s</a>' % (path(lang), text["title"])
            if i > 0:
                nav += " " + link(entries[i - 1], lang, "prev")
            if i + 1 < len(entries):
                nav += " " + link(entries[i + 1], lang, "next")
            write(lang, e["slug"], kind="word", title="%s — %s" % (H.escape(e["word"]), text["title"]),
                  desc=H.escape(without_furigana(meaning(e, lang)[0][0]).replace("*", "")), body=render(e, lang), nav=nav)

        missing = [e["word"] for e in entries if not e["paras"][lang]]
        print("URETILDI %-15s - %d kelime%s" % (path(lang).strip("/") + "/", len(entries),
              " (cevirisi eksik: %s)" % ", ".join(missing) if missing else ""))

    return [{l: (SITE + path(l, slug), os.path.relpath(os.path.join(folder(l, slug), "index.html"), ROOT))
             for l in TEXT} for slug in [""] + [e["slug"] for e in entries]]


if __name__ == "__main__":
    build()
