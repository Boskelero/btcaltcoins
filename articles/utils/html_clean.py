# utils/html_clean.py
from bs4 import BeautifulSoup

# inline styles we don't want on pasted content/links
DROP_PREFIXES = ("color:", "background-color:", "text-decoration:", "border-bottom:")

def _strip_styles(tag):
    style = (tag.get("style") or "")
    if not style:
        return
    bits = [s.strip() for s in style.split(";") if s.strip()]
    bits = [b for b in bits if not any(b.lower().startswith(p) for p in DROP_PREFIXES)]
    if bits:
        tag["style"] = ";".join(bits)
    else:
        tag.attrs.pop("style", None)

def _merge_anchor_attrs(src, dst):
    # merge rel tokens from both anchors
    rel_dst = set((dst.get("rel") or "").split())
    rel_src = set((src.get("rel") or "").split())

    # if the helper flag is present on either <a>, enforce _blank + security + nofollow
    if src.get("data-nfb") == "1" or dst.get("data-nfb") == "1":
        dst["target"] = "_blank"
        rel_dst.update({"nofollow", "noopener", "noreferrer"})

    # carry over any tokens already present
    rel = rel_dst | rel_src
    if rel:
        dst["rel"] = " ".join(sorted(rel))
    else:
        dst.attrs.pop("rel", None)

    # clean helper flags and remove the source anchor
    dst.attrs.pop("data-nfb", None)
    src.decompose()

def clean_links_and_colors(html: str) -> str:
    soup = BeautifulSoup(html or "", "html.parser")

    # 1) unwrap <a><span>…</span></a> to plain <a>…</a>
    for a in soup.find_all("a"):
        if len(a.contents) == 1 and getattr(a.contents[0], "name", None) == "span":
            a.contents[0].unwrap()

    # 2) merge attribute-only <a> (no href) into adjacent real link
    for a in list(soup.find_all("a")):
        if a.get("href"):
            continue
        # try next sibling anchor with href
        nxt = a.next_sibling
        while hasattr(nxt, "strip") and not str(nxt).strip():
            nxt = getattr(nxt, "next_sibling", None)
        if getattr(nxt, "name", None) == "a" and nxt.get("href"):
            _merge_anchor_attrs(a, nxt)
            continue
        # try previous sibling anchor with href
        prv = a.previous_sibling
        while hasattr(prv, "strip") and not str(prv).strip():
            prv = getattr(prv, "previous_sibling", None)
        if getattr(prv, "name", None) == "a" and prv.get("href"):
            _merge_anchor_attrs(a, prv)
            continue
        # otherwise unwrap it
        a.unwrap()

    # 3) strip problematic inline styles on anchors and their children
    for a in soup.find_all("a"):
        _strip_styles(a)
        for child in a.find_all(True):
            _strip_styles(child)

    # also strip the same styles on loose spans from Google Docs
    for span in soup.find_all("span"):
        _strip_styles(span)

    # 4) enforce security rels and combined toggle semantics
    for a in soup.find_all("a"):
        rel = set((a.get("rel") or "").split())

        # if author chose "No-Follow + New window"
        if a.get("data-nfb") == "1":
            a["target"] = "_blank"
            rel.update({"nofollow", "noopener", "noreferrer"})

        # any _blank link must have noopener/noreferrer
        if a.get("target") == "_blank":
            rel.update({"noopener", "noreferrer"})

        if rel:
            a["rel"] = " ".join(sorted(rel))
        else:
            a.attrs.pop("rel", None)

        a.attrs.pop("data-nfb", None)

    # 5) remove empty/broken anchors
    for a in soup.find_all("a"):
        if not a.get("href") or not a.get_text(strip=True):
            a.unwrap()

    return str(soup)
