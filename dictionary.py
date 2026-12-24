#!/usr/bin/env python3
"""dictionary/words.md -> [en/|ja/]dictionary/index.html + .../<kelime>/index.html

Tek kaynak words.md. Bicimi:

    # kelime

    aciklama; bos satirla birden fazla paragraf olabilir, *italik* calisir

    en: ingilizce aciklama
    ja: japonca aciklama

    > alinti, satir satir
    — kaynak (istege bagli)

    etiket: bir etiket, baska bir etiket (istege bagli)

Alintinin yazari kendiliginden etiket olur: "— Murat Menteş - Derde Deva Randevu"
kaynaginda " - " oncesi. Her etiketin kendi sayfasi var: dictionary/tag/<etiket>/.

Furigana: {漢字|かんじ}. Alintida da aciklamada da calisir.

Cevirinin ilk paragrafi cumle degil de kisa bir karsiliksa ("ja: {故人|こじん}") o dilin
sayfasinda buyuk baslik o olur, Turkcesi alta gecer. Aciklama da varsa ayri paragrafa yaz:

    ja: {心|こころ}

    ja: 愛や願い、優しさの源とされる内なる世界。

Karsiligi olmayan dilde baslik Turkce kalir. Diger dillerin yalnizca karsiligi altta gorunur. Kelime ve alintilar cevrilmez.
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
import unicodedata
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
        "all": "tümü",
        "words": "kelimeler",
        "intro": "burası bir kaynak değil, zaman içinde denk geldiğim kelimelerin olduğu bir yer",
        "note": "her sözcük zaman içerisinde, elle yazıyorum",
        "name": "emre üçtepe",
    },
    "en": {
        "label": "EN",
        "title": "dictionary",
        "all": "all",
        "words": "words",
        "intro": "this is not a reference, just a place for the words i have come across over time",
        "note": "every word, over time, written by hand",
        "name": "emre üçtepe",
    },
    "ja": {
        "label": "日本語",
        "title": "辞書",
        "all": "すべて",
        "words": "言葉",
        "intro": "ここは資料ではなく、時とともに出会った言葉を集めた場所です",
        "note": "どの言葉も、時間をかけて手で書いています",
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
<body class="{kind}">{aside}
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


def tag_slug(tag):
    """bashō -> basho; yalnizca Latin vurgulari atilir, Japonca dakuten kalir."""
    plain = re.sub("[\u0300-\u036f]", "", unicodedata.normalize("NFD", slugify(lower(tag))))
    return unicodedata.normalize("NFC", plain)


def author(source):
    """Murat Menteş - Derde Deva Randevu -> Murat Menteş"""
    return re.split(r"\s+[-–—]\s+", source)[0]


def add_tag(entry, tag):
    tag = without_furigana(tag).replace("*", "").strip()
    if tag_slug(tag):
        entry["tags"].setdefault(tag_slug(tag), tag)


def parse(text):
    entries, slugs = [], set()
    for chunk in re.split(r"^# +", text, flags=re.M)[1:]:
        head, _, rest = chunk.partition("\n")
        entry = {"word": lower(head.strip()), "paras": {l: [] for l in TEXT}, "quotes": [], "tags": {}}
        entry["slug"] = slugify(entry["word"])
        for block in re.split(r"\n\s*\n", rest.strip()):
            lines = [l.strip() for l in block.splitlines() if l.strip()]
            if not lines:
                continue
            if lines[0].startswith(">"):
                said = [l[1:].strip() for l in lines if l.startswith(">")]
                source = " ".join(l.lstrip("—- ") for l in lines if not l.startswith(">"))
                entry["quotes"].append((said, source))
                add_tag(entry, author(source))
            elif lines[0].startswith("etiket:"):
                for tag in " ".join(lines)[len("etiket:"):].split(","):
                    add_tag(entry, tag)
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


def shown_lang(entry, lang):
    """Buyuk gorunecek aciklamanin dili; ceviri yoksa Turkce."""
    return lang if entry["paras"][lang] else SOURCE_LANG


def split(entry, lang):
    """(kelimenin o dildeki karsiligi ya da None, aciklama paragraflari)"""
    paras = entry["paras"][lang]
    if lang == SOURCE_LANG:
        return entry["word"], paras
    if paras and len(without_furigana(paras[0])) <= 40 and not re.search(r"[.;:!?。；：！？]", paras[0]):
        return paras[0], paras[1:]
    return None, paras


def label(entry, lang):
    """Listelerde gorunen ad: o dildeki karsiligi, yoksa Turkcesi. (duz yazi, lang ozniteligi)"""
    own = split(entry, lang)[0]
    if own and lang != SOURCE_LANG:
        return without_furigana(own).replace("*", ""), ""
    return entry["word"], "" if lang == SOURCE_LANG else ' lang="%s"' % SOURCE_LANG


def meaning(entry, lang):
    """(paragraflar, lang ozniteligi); ceviri yoksa Turkcesi, dili isaretlenerek."""
    shown = shown_lang(entry, lang)
    word, paras = split(entry, shown)
    return paras or [word], "" if shown == lang else ' lang="%s"' % shown


def width(text):
    """Baslik boyu icin harf sayisi; Japonca harfler iki Latin harfi kadar yer tutar."""
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in without_furigana(text))


def render(entry, lang):
    shown = shown_lang(entry, lang)
    word, paras = split(entry, shown)
    title_lang = shown if word else SOURCE_LANG
    word = word or entry["word"]
    out = ['    <p class="num">%d</p>' % entry["number"]]
    out += ['    <h1%s style="--len: %d; view-transition-name: w-%s">%s</h1>'
            % ("" if title_lang == lang else ' lang="%s"' % title_lang, width(word), entry["slug"],
               H.escape(word) if title_lang == SOURCE_LANG else inline(word))]
    if paras:
        out.append('    <div class="meaning"%s>' % ("" if shown == lang else ' lang="%s"' % shown))
        out += ["      <p>%s</p>" % inline(p) for p in paras]
        out.append("    </div>")
    for said, source in entry["quotes"]:
        # Kana varsa Japonca isaretle: kanji dogru bolgesel bicimle cizilsin
        said_lang = ' lang="ja"' if re.search("[\u3040-\u30ff]", "".join(said)) else ""
        out += ["    <figure>", "      <blockquote%s>%s</blockquote>" % (said_lang, "<br>".join(map(inline, said)))]
        if source:
            out.append("      <figcaption>%s</figcaption>" % inline(source))
        out.append("    </figure>")
    # Diger dillerdeki karsiliklar tek satirda: "deceased, 故人"; aciklamalari yalnizca kendi sayfalarinda
    words = []
    for l in TEXT:
        own = split(entry, l)[0]
        if own and l not in (shown, title_lang):
            words.append('<span lang="%s">%s</span>' % (l, H.escape(own) if l == SOURCE_LANG else inline(own)))
    if words:
        out.append('    <p class="others">%s</p>' % ", ".join(words))
    return "\n".join(out)


def path(lang, slug=""):
    """Sayfanin site icindeki adresi: /dictionary/ilim/, /en/dictionary/ilim/ ..."""
    prefix = "" if lang == SOURCE_LANG else "/" + lang
    return "%s/dictionary/%s" % (prefix, quote(slug) + "/" if slug else "")


def folder(lang, slug=""):
    return os.path.join(ROOT, "" if lang == SOURCE_LANG else lang, "dictionary", slug)


def link(entry, lang, rel):
    name, attr = label(entry, lang)
    text = ("← %s" if rel == "prev" else "%s →") % H.escape(name)
    return '<a href="%s" rel="%s"%s>%s</a>' % (path(lang, entry["slug"]), rel, attr, text)


def tag_path(lang, slug):
    return path(lang, "tag/" + slug)


def word_list(entries, current, lang):
    """Kelime sayfasinin yanindaki (dar ekranda ustundeki) liste. nav degil aside:
    gecis glitch'i main ve nav'i oynatiyor, liste yerinde sabit kalsin."""
    items = []
    for e in entries:
        name, attr = label(e, lang)
        items.append('      <li><a href="%s"%s%s>%s</a></li>'
                     % (path(lang, e["slug"]), attr, ' aria-current="page"' if e is current else "", H.escape(name)))
    return """
  <aside class="words" aria-label="%s">
    <ul>
%s
    </ul>
  </aside>
  <script>
    function centerWord() {
      let box = document.querySelector('.words');
      let a = box.querySelector('[aria-current]').getBoundingClientRect(), b = box.getBoundingClientRect();
      box.scrollTop += a.top - b.top - (b.height - a.height) / 2;
      box.scrollLeft += a.left - b.left - (b.width - a.width) / 2;
    }
    centerWord();
    document.fonts.ready.then(centerWord); // font gelince genislikler degisir
  </script>""" % (TEXT[lang]["words"], "\n".join(items))


def tag_links(entry, lang):
    # render()'in disinda: masaustu uygulamasi render()'i kullaniyor, orada baglanti calismaz
    if not entry["tags"]:
        return ""
    return '\n    <div class="tags">%s</div>' % " ".join(
        '<a href="%s" rel="tag">%s</a>' % (tag_path(lang, slug), H.escape(name)) for slug, name in entry["tags"].items())


def write_index(lang, entries, tags, current=None):
    """Butun kelimeler ya da (current verilirse) tek etiketin kelimeleri."""
    text = TEXT[lang]
    filters = [(None, path(lang), text["all"], len(entries))]
    filters += [(slug, tag_path(lang, slug), name, sum(slug in e["tags"] for e in entries))
                for slug, name in tags.items()]
    row = "\n".join('      <a href="%s"%s>%s <span class="num">%d</span></a>'
                    % (url, ' aria-current="page"' if slug == current else "", H.escape(name), count)
                    for slug, url, name, count in filters)
    shown = [e for e in entries if current is None or current in e["tags"]]
    items = []
    for e in shown:
        name, name_attr = label(e, lang)
        paras, attr = meaning(e, lang)
        if lang != SOURCE_LANG and shown_lang(e, lang) == lang and not split(e, lang)[1]:
            # Aciklamasi yok; karsiligi iki kez yazmak yerine Turkcesini goster
            paras, attr = [e["word"]], ' lang="%s"' % SOURCE_LANG
        items.append(
            '      <li><a href="%s"><span class="num">%d</span> '
            '<span class="term"%s style="view-transition-name: w-%s">%s</span> '
            '<span class="gloss"%s>%s</span></a></li>'
            % (path(lang, e["slug"]), e["number"], name_attr, e["slug"], H.escape(name), attr, inline(without_furigana(paras[0]))))
    home = "/" if lang == SOURCE_LANG else "/%s/" % lang
    if current is None:
        title = "%s — %s" % (text["title"], "Emre Üçtepe" if lang != "ja" else text["name"])
        desc = text["intro"]
        nav = '<a href="%s">%s</a>' % (home, text["name"])
    else:
        title = "%s — %s" % (H.escape(tags[current]), text["title"])
        desc = "%s: %s" % (tags[current], ", ".join(label(e, lang)[0] for e in shown))
        nav = '<a href="%s">%s</a>' % (path(lang), text["title"])
    body = '    <h1>%s</h1>\n    <p class="intro">%s<br>%s</p>\n' % (text["title"], text["intro"], text["note"])
    if tags:
        body += '    <div class="tags">\n%s\n    </div>\n' % row
    write(lang, "tag/" + current if current else "", kind="index", title=title, desc=H.escape(desc), aside="",
          body=body + "    <ul>\n%s\n    </ul>" % "\n".join(items), nav=nav)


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
    tags = {}
    for e in entries:
        for slug, name in e["tags"].items():
            tags.setdefault(slug, name)

    # Ana sayfadaki "gunun kelimesi" baloncugu (js/word-of-day.js) bunu okur
    with open(os.path.join(folder(SOURCE_LANG), "words.json"), "w", encoding="utf-8") as f:
        json.dump([[e["slug"], e["word"]] for e in entries], f, ensure_ascii=False)
        f.write("\n")

    for lang, text in TEXT.items():
        # words.md'den cikarilan kelimenin eski sayfasi yayinda kalmasin
        for base, alive in ((folder(lang), slugs), (folder(lang, "tag"), tags)):
            for name in os.listdir(base) if os.path.isdir(base) else []:
                old = os.path.join(base, name)
                if os.path.isdir(old) and name not in alive and os.listdir(old) == ["index.html"]:
                    shutil.rmtree(old)

        for current in [None] + list(tags):
            write_index(lang, entries, tags, current)

        for i, e in enumerate(entries):
            nav = '<a href="%s">%s</a>' % (path(lang), text["title"])
            if i > 0:
                nav += " " + link(entries[i - 1], lang, "prev")
            if i + 1 < len(entries):
                nav += " " + link(entries[i + 1], lang, "next")
            own = split(e, lang)[0]
            name = e["word"] if own in (None, e["word"]) else "%s (%s)" % (
                without_furigana(own).replace("*", ""), e["word"])
            write(lang, e["slug"], kind="word", title="%s — %s" % (H.escape(name), text["title"]),
                  desc=H.escape(without_furigana(meaning(e, lang)[0][0]).replace("*", "")), nav=nav,
                  body=render(e, lang) + tag_links(e, lang), aside=word_list(entries, e, lang))

        missing = [e["word"] for e in entries if not e["paras"][lang]]
        print("URETILDI %-15s - %d kelime%s" % (path(lang).strip("/") + "/", len(entries),
              " (cevirisi eksik: %s)" % ", ".join(missing) if missing else ""))

    return [{l: (SITE + path(l, slug), os.path.relpath(os.path.join(folder(l, slug), "index.html"), ROOT))
             for l in TEXT} for slug in [""] + [e["slug"] for e in entries] + ["tag/" + t for t in tags]]


if __name__ == "__main__":
    build()
