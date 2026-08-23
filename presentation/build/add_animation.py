#!/usr/bin/env python3
"""
Inject slide transitions and entrance builds into the deck.

    python3 add_animation.py in.pptx out.pptx

python-pptx has no animation API, so this edits the slide XML directly:
  * <p:transition> — one per slide, varied by the slide's role
  * <p:timing>     — one click group per narrative unit, so the slide builds
                     idea by idea rather than line by line

A unit is a whole idea: a card reveals together with everything sitting inside
it, and loose shapes sharing a row (a bullet dot with its heading and body)
reveal together too. Splitting a card from its own caption breaks the point in
half and makes the narrative hard to carry, so the grouping is containment-aware
rather than purely positional. Order is heading → content units → key point.
The template's footer strip is never animated.
"""
import sys, os, re, zipfile, shutil
from lxml import etree

IN  = sys.argv[1] if len(sys.argv) > 1 else "../SMCP_MVP_Conference_Deck_Novia.pptx"
OUT = sys.argv[2] if len(sys.argv) > 2 else IN

P   = "http://schemas.openxmlformats.org/presentationml/2006/main"
A   = "http://schemas.openxmlformats.org/drawingml/2006/main"
NS  = {"p": P, "a": A}
EMU = 914400

# slide index (1-based) -> transition XML fragment
TRANSITIONS = {
    1:  '<p:fade/>',                       # cover — settle in
    2:  '<p:push dir="l"/>',               # the argument moves forward
    3:  '<p:push dir="l"/>',
    4:  '<p:push dir="l"/>',
    5:  '<p:push dir="l"/>',
    6:  '<p:fade/>',                       # architecture — let it arrive calmly
    7:  '<p:wipe dir="r"/>',               # the reveal
    8:  '<p:cover dir="l"/>',              # demo sequence — walking through the app
    9:  '<p:cover dir="l"/>',
    10: '<p:cover dir="l"/>',
    11: '<p:cover dir="l"/>',
    12: '<p:cover dir="l"/>',
    13: '<p:split orient="horz" dir="out"/>',   # the two-column verdict
    14: '<p:push dir="l"/>',
    15: '<p:fade/>',                       # consortium
    16: '<p:fade/>',                       # thank you
}
SPEED = {1: "slow", 6: "slow", 15: "slow", 16: "slow"}
AUTO_START = {1, 15, 16}          # these assemble on their own; the rest wait for a click

FADE_MS   = 420                   # per-shape fade duration
BAND_GAP  = 190                   # pause between bands
BAND_SNAP = 0.5                   # inches — shapes within this band animate together
MAX_BANDS = 8                     # heading + content units + the key point


def emu_in(v):
    return (v or 0) / EMU


def animatable(sld):
    """Group the slide into narrative units, in reading order.

    A unit is a whole idea, not a line of text: a card reveals together with
    everything sitting inside it, and loose shapes on the same row (a bullet dot
    with its heading and body) reveal together too. Revealing a card and then its
    own caption as two separate steps breaks the point in half, which is what
    this grouping exists to prevent.
    """
    tree = sld.find(f"{{{P}}}cSld").find(f"{{{P}}}spTree")
    shapes = []            # (sid, left, top, right, bottom, is_container)
    for el in tree:
        if etree.QName(el).localname not in ("sp", "pic", "graphicFrame", "grpSp"):
            continue
        nv = el.find(f".//{{{P}}}cNvPr")
        # scope to the shape's own xfrm — a bare .//a:ext also matches the
        # <a:ext uri="..."> entries inside extLst, which carry no cx/cy
        xfrm = el.find(f".//{{{A}}}xfrm")
        if nv is None or xfrm is None:
            continue
        off = xfrm.find(f"{{{A}}}off")
        ext = xfrm.find(f"{{{A}}}ext")
        if off is None or ext is None:
            continue
        x, y = emu_in(int(off.get("x"))), emu_in(int(off.get("y")))
        w, h = emu_in(int(ext.get("cx"))), emu_in(int(ext.get("cy")))
        if y >= 6.72:                          # template footer strip stays put
            continue
        geom = el.find(f".//{{{A}}}prstGeom")
        is_card = geom is not None and geom.get("prst") == "roundRect"
        shapes.append([nv.get("id"), x, y, x + w, y + h, is_card, w * h])

    cards = [s for s in shapes if s[5]]
    units = {}                                 # card sid -> [member sids]
    loose = []
    for s in shapes:
        sid, x, y, r, b, is_card, area = s
        if is_card:
            units.setdefault(sid, []).insert(0, sid)
            continue
        cx, cy = (x + r) / 2, (y + b) / 2
        inside = [c for c in cards if c[1] <= cx <= c[3] and c[2] <= cy <= c[4]]
        if inside:
            host = min(inside, key=lambda c: c[6])   # smallest enclosing card
            units.setdefault(host[0], []).append(sid)
        else:
            loose.append(s)

    groups = []                                # (sort_top, sort_left, [sids])
    for c in cards:
        groups.append((c[2], c[1], units.get(c[0], [c[0]])))
    # loose shapes band together by row; anything in the heading zone is band 0
    rows = {}
    for sid, x, y, r, b, _, _ in loose:
        band = -1.0 if y < 2.0 else round(y / BAND_SNAP) * BAND_SNAP
        rows.setdefault(band, []).append((x, sid))
    for band, members in rows.items():
        members.sort()
        groups.append((band, members[0][0], [m[1] for m in members]))

    groups.sort(key=lambda g: (g[0], g[1]))
    bands = [g[2] for g in groups]

    # each unit is a click; cap the total, merging whole units only — never
    # splitting one, and never folding the heading or the closing key point in
    while len(bands) > MAX_BANDS and len(bands) > 3:
        i = min(range(1, len(bands) - 2),
                key=lambda j: len(bands[j]) + len(bands[j + 1]))
        bands[i] = bands[i] + bands[i + 1]
        del bands[i + 1]
    return bands


def effect(cid, spid, node_type, delay):
    """One fade-in effect on a shape."""
    return (
        f'<p:par><p:cTn id="{cid}" presetID="10" presetClass="entr" presetSubtype="0" '
        f'fill="hold" grpId="0" nodeType="{node_type}">'
        f'<p:stCondLst><p:cond delay="{delay}"/></p:stCondLst><p:childTnLst>'
        f'<p:set><p:cBhvr><p:cTn id="{cid+1}" dur="1" fill="hold">'
        f'<p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>'
        f'<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>'
        f'</p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
        f'<p:animEffect transition="in" filter="fade">'
        f'<p:cBhvr><p:cTn id="{cid+2}" dur="{FADE_MS}"/>'
        f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>'
        f'</p:childTnLst></p:cTn></p:par>'
    )


def timing_xml(bands, auto):
    """One click group per band: heading first, then each content band in turn.

    `auto` chains the groups without waiting for a click — used on the cover and
    closing slides, which should assemble themselves while the presenter talks.
    """
    if not bands:
        return None
    cid, groups = 5, []
    for bi, band in enumerate(bands):
        effects = []
        for si, spid in enumerate(band):
            if si == 0:
                nt, delay = ("afterEffect" if (auto or bi > 0) else "clickEffect"), 0
            else:
                nt, delay = "withEffect", 0
            effects.append(effect(cid, spid, nt, delay))
            cid += 3
        # band 0 on an auto slide starts by itself; every other group waits
        trigger = "0" if (auto and bi == 0) else ("%d" % BAND_GAP if auto else "indefinite")
        groups.append(
            f'<p:par><p:cTn id="{cid}" fill="hold">'
            f'<p:stCondLst><p:cond delay="{trigger}"/></p:stCondLst><p:childTnLst>'
            f'<p:par><p:cTn id="{cid+1}" fill="hold">'
            f'<p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>'
            + "".join(effects) +
            '</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>'
        )
        cid += 2
    return (
        '<p:timing><p:tnLst><p:par>'
        '<p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
        '<p:seq concurrent="1" nextAc="seek">'
        '<p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
        + "".join(groups) +
        '</p:childTnLst></p:cTn>'
        '<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
        '<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst>'
        '</p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'
    )


def sync_click_count(tmp, slide_rel, n_bands):
    """Rewrite the 'N clicks' figure in the speaker notes to the real build count.

    The notes are authored before the animation is generated, so the two drift
    apart the moment a slide gains or loses a shape. Rewriting here means the
    presenter's click budget is never a guess.
    """
    rels_path = os.path.join(tmp, os.path.dirname(slide_rel), "_rels",
                             os.path.basename(slide_rel) + ".rels")
    if not os.path.exists(rels_path):
        return
    rels = etree.parse(rels_path)
    target = None
    for r in rels.getroot():
        if r.get("Type", "").endswith("/notesSlide"):
            target = r.get("Target")
    if not target:
        return
    npath = os.path.normpath(os.path.join(tmp, os.path.dirname(slide_rel), target))
    if not os.path.exists(npath):
        return
    ntree = etree.parse(npath)
    changed = False
    for t in ntree.getroot().iter(f"{{{A}}}t"):
        if t.text and re.search(r"\d+\s+clicks", t.text):
            t.text = re.sub(r"\d+\s+clicks", "%d clicks" % n_bands, t.text)
            changed = True
    if changed:
        ntree.write(npath, xml_declaration=True, encoding="UTF-8", standalone=True)


def main():
    tmp = "/tmp/_anim_unpack"
    shutil.rmtree(tmp, ignore_errors=True)
    with zipfile.ZipFile(IN) as z:
        z.extractall(tmp)
        names = z.namelist()

    slides = sorted(
        [n for n in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)],
        key=lambda n: int(re.search(r"(\d+)", os.path.basename(n)).group(1)),
    )
    # slide order in the package is not presentation order — read sldIdLst
    pres = etree.parse(os.path.join(tmp, "ppt/presentation.xml"))
    rels = etree.parse(os.path.join(tmp, "ppt/_rels/presentation.xml.rels"))
    RID = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
    rmap = {r.get("Id"): r.get("Target") for r in rels.getroot()}
    order = []
    for sid in pres.getroot().find(f"{{{P}}}sldIdLst"):
        tgt = rmap[sid.get(RID)].replace("../", "ppt/").replace("slides/", "slides/")
        order.append(tgt if tgt.startswith("ppt/") else "ppt/" + tgt)

    for idx, rel in enumerate(order, start=1):
        path = os.path.join(tmp, rel)
        tree = etree.parse(path)
        sld = tree.getroot()
        for tag in ("transition", "timing"):
            for old in sld.findall(f"{{{P}}}{tag}"):
                sld.remove(old)
        frag = TRANSITIONS.get(idx, '<p:fade/>')
        spd = SPEED.get(idx, "med")
        tr = etree.fromstring(
            f'<p:transition xmlns:p="{P}" spd="{spd}" advClick="1">{frag}</p:transition>')
        sld.append(tr)
        bands = animatable(sld)
        tx = timing_xml(bands, auto=(idx in AUTO_START))
        if tx:
            sld.append(etree.fromstring(tx.replace("<p:timing>", f'<p:timing xmlns:p="{P}">', 1)))
        tree.write(path, xml_declaration=True, encoding="UTF-8", standalone=True)
        sync_click_count(tmp, rel, len(bands))
        print("slide %2d  %-28s bands=%d shapes=%d"
              % (idx, frag, len(bands), sum(len(b) for b in bands)))

    if os.path.exists(OUT):
        os.remove(OUT)
    zf = zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED)
    for root, _, files in os.walk(tmp):
        for f in files:
            full = os.path.join(root, f)
            zf.write(full, os.path.relpath(full, tmp))
    zf.close()
    print("wrote", OUT)


if __name__ == "__main__":
    main()
