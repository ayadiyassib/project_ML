#!/usr/bin/env python3
"""Build deliverables/slides_group.pptx — 15-slide group presentation.

Layout is ported 1:1 from slides_group.html (1280x720 px -> 13.333x7.5 in,
1 px = 1/96 in, 1 px = 0.75 pt).
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
SHOTS = ROOT / "deliverables" / "screenshots_group"
OUT = ROOT / "deliverables" / "slides_group.pptx"

FONT, MONO = "Inter", "Consolas"


def C(h):
    return RGBColor.from_string(h)


PAPER, INK, INK2, INK3 = C("F3EEE4"), C("16130F"), C("4A4239"), C("8A8072")
LINE, LINE2 = C("D3C8B6"), C("E5DBC9")
ACCENT, GREEN = C("B8323C"), C("4E9A6A")
DARK, DLINE, DINK, DINK2, DINK3 = C("14110E"), C("2C2722"), C("F3EEE4"), C("B3A897"), C("766C5F")
CARD, CARD_LINE, CARD_LINE2 = C("0B0A0A"), C("2A2624"), C("221E1C")

TOTAL = 15


def X(px):
    return Inches(px / 96)


def F(px):
    return Pt(px * 0.75)


# ---------------------------------------------------------------- primitives
def new_slide(prs, dark=False):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = DARK if dark else PAPER
    return s


def rect(s, x, y, w, h, fill=None, line=None, lw=0.75, shape=MSO_SHAPE.RECTANGLE):
    sh = s.shapes.add_shape(shape, X(x), X(y), X(w), X(h))
    sh.shadow.inherit = False
    if fill is None:
        sh.fill.background()
    else:
        sh.fill.solid()
        sh.fill.fore_color.rgb = fill
    if line is None:
        sh.line.fill.background()
    else:
        sh.line.color.rgb = line
        sh.line.width = Pt(lw)
    return sh


def hline(s, x, y, w, color=LINE, lw=0.75):
    sh = s.shapes.add_connector(1, X(x), X(y), X(x + w), X(y))
    sh.line.color.rgb = color
    sh.line.width = Pt(lw)


def vline(s, x, y, h, color=LINE2, lw=0.75):
    sh = s.shapes.add_connector(1, X(x), X(y), X(x), X(y + h))
    sh.line.color.rgb = color
    sh.line.width = Pt(lw)


def txt(s, x, y, w, h, paras, size=12, color=INK2, weight=400, line=1.25,
        align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, mono=False, italic=False):
    box = s.shapes.add_textbox(X(x), X(y), X(w), X(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor

    if isinstance(paras, str):
        paras = [paras]
    flat = []
    for p in paras:
        if isinstance(p, str) and "\n" in p:
            flat.extend(p.split("\n"))
        else:
            flat.append(p)

    for i, p in enumerate(flat):
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = align
        para.space_before = Pt(0)
        para.space_after = Pt(0)
        runs = p if isinstance(p, list) else [p]
        biggest = max([size] + [r[1].get("s", size) for r in runs if not isinstance(r, str)])
        para.line_spacing = Pt(biggest * 0.75 * line)
        for run in runs:
            text, o = (run, {}) if isinstance(run, str) else run
            r = para.add_run()
            r.text = text
            f = r.font
            f.name = MONO if o.get("mono", mono) else FONT
            f.size = F(o.get("s", size))
            f.bold = o.get("b", weight >= 600)
            f.italic = o.get("i", italic)
            f.color.rgb = o.get("c", color)
            if o.get("spc"):
                f._rPr.set("spc", str(o["spc"]))
    return box


def micro(s, x, y, w, text, dark=False, size=10, spc=120):
    txt(s, x, y, w, size * 1.6, text.upper(), size=size,
        color=DINK3 if dark else INK3, weight=600, line=1.1,
        mono=False)
    # letter-spacing on the single run
    sh = s.shapes[-1]
    for p in sh.text_frame.paragraphs:
        for r in p.runs:
            r.font._rPr.set("spc", str(spc))


def footer(s, label, n, dark=False):
    ink3 = DINK3 if dark else INK3
    hline(s, 76, 676, 1128, DLINE if dark else LINE)
    micro(s, 76, 684, 700, label, dark=dark)
    txt(s, 1040, 684, 164, 14, f"{n:02d} / {TOTAL}", size=10,
        color=ink3, weight=500, align=PP_ALIGN.RIGHT)


def picture(s, name, x, y, w, h, border=LINE):
    path = SHOTS / name
    pic = s.shapes.add_picture(str(path), X(x), X(y), X(w), X(h))
    iw, ih = pic.image.size
    box_ar, img_ar = w / h, iw / ih
    if img_ar > box_ar:                      # too wide: crop right
        pic.crop_right = 1 - box_ar / img_ar
    else:                                    # too tall: crop bottom
        pic.crop_bottom = 1 - img_ar / box_ar
    if border is not None:
        pic.line.color.rgb = border
        pic.line.width = Pt(0.75)
    return pic


def caption(s, x, y, left, right, dark=False):
    c = DINK3 if dark else INK3
    txt(s, x, y, 520, 16, left, size=10.5, color=c, line=1.2)
    txt(s, x + 448, y, 200, 16, right, size=9.5, color=c, line=1.2,
        align=PP_ALIGN.RIGHT, mono=True)


def stat(s, x, y, w, number, label, dark=False, nsize=42):
    txt(s, x, y, w, nsize * 1.25, number, size=nsize,
        color=DINK if dark else INK, weight=650, line=1.0)
    txt(s, x, y + nsize + 26, w - 12, 40, label, size=10.5,
        color=DINK3 if dark else INK3, line=1.45)


def chips(s, x, y, w, items, dark=False, hot=(), size=10):
    cx, cy = x, y
    for t in items:
        tw = 20 + int(len(t) * size * 0.56)
        if cx + tw > x + w:
            cx, cy = x, cy + 27
        hot_item = t in hot
        sh = rect(s, cx, cy, tw, 24,
                  line=ACCENT if hot_item else (DLINE if dark else LINE),
                  shape=MSO_SHAPE.ROUNDED_RECTANGLE)
        sh.adjustments[0] = 0.5
        tf = sh.text_frame
        tf.word_wrap = False
        tf.margin_left = tf.margin_right = 0
        tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = t
        r.font.name = FONT
        r.font.size = F(size)
        r.font.color.rgb = DINK if (dark and hot_item) else (DINK2 if dark else INK2)
        cx += tw + 6
    return cy + 27


def notes(s, text):
    s.notes_slide.notes_text_frame.text = text


# -------------------------------------------------------------------- slides
def s01_cover(prs):
    s = new_slide(prs)
    rect(s, 76, 57, 13, 13, ACCENT)
    txt(s, 99, 50, 300, 26, "ML Studio", size=15, color=INK, weight=600)

    txt(s, 76, 124, 740, 260, [
        "De la donnée",
        "brute au modèle",
        ["déployé", (".", {"c": ACCENT})],
    ], size=84, color=INK, weight=620, line=0.94)
    txt(s, 76, 392, 545, 90,
        "Un atelier complet pour importer, explorer, prétraiter, entraîner, "
        "diagnostiquer et exporter — sans écrire une ligne de code.",
        size=18.5, color=INK2, line=1.45)

    micro(s, 852, 370, 300, "L'équipe")
    team = [
        ("01", "Yassir Ayadi", "Architecture · Interface · Documentation"),
        ("02", "Yassir Hannaoui", "Ingestion · Prétraitement"),
        ("03", "Achraf Leklib", "EDA · Visualisations"),
        ("04", "Abajja Mohammed", "Moteur ML · Évaluation · Export"),
    ]
    for i, (n, name, role) in enumerate(team):
        y = 394 + i * 58
        hline(s, 852, y, 352, LINE2)
        txt(s, 852, y + 14, 26, 16, n, size=10, color=INK3, weight=600)
        txt(s, 888, y + 11, 300, 22, name, size=15, color=INK, weight=600)
        micro(s, 888, y + 34, 300, role, size=9)

    hline(s, 76, 626, 1128, LINE)
    meta = [
        (76, 332, "Projet", "ML Studio · Groupe 4"),
        (408, 320, "Stack", "Django · scikit-learn · Plotly"),
        (729, 237, "Format", "15 diapositives · 12–15 min"),
        (966, 238, "Date", "13 décembre 2026"),
    ]
    for x, w, lab, val in meta:
        micro(s, x, 634, w, lab)
        txt(s, x, 652, w, 20, val, size=14, color=INK, weight=600)

    footer(s, "Présentation de groupe · ML Studio", 1)
    notes(s, "Couverture. Se présenter en 20 secondes : un atelier ML complet, "
             "100 % Python, construit par quatre personnes sur un seul pipeline. "
             "Annoncer le fil : données → exploration → prétraitement → modèles → "
             "diagnostics → export.")


def s02_thesis(prs):
    s = new_slide(prs, dark=True)
    micro(s, 76, 52, 400, "La thèse", dark=True)
    txt(s, 76, 84, 1060, 160, [
        "Un modèle n'est jamais",
        ["meilleur que sa chaîne", (".", {"c": ACCENT})],
    ], size=76, color=DINK, weight=620, line=1.0)
    txt(s, 76, 264, 610, 90,
        "Ingestion, exploration, prétraitement, entraînement, diagnostics, export : "
        "six étapes, un seul état partagé. Si un maillon ment, tout le reste hérite "
        "du mensonge.", size=19, color=DINK2, line=1.45)

    steps = [
        ("01", "Données", "Lire, profiler, détecter la cible."),
        ("02", "Exploration", "Corrélations, distributions, trous."),
        ("03", "Prétraitement", "Imputer, encoder, découper sans fuite."),
        ("04", "Entraînement", "11 algorithmes, validation croisée."),
        ("05", "Diagnostics", "Confusion, ROC, importance, PCA."),
        ("06", "Export", "Pipeline autonome, CSV, PDF, inférence."),
    ]
    hline(s, 76, 560, 1128, DLINE)
    for i, (n, title, desc) in enumerate(steps):
        x = 76 + i * 188
        rect(s, x, 556, 7, 7, ACCENT, shape=MSO_SHAPE.OVAL)
        txt(s, x, 574, 170, 14, n, size=10, color=DINK3, weight=600)
        txt(s, x, 594, 175, 20, title, size=15, color=DINK, weight=600)
        txt(s, x, 618, 152, 50, desc, size=11, color=DINK2, line=1.45)

    footer(s, "Thèse · ML Studio", 2, dark=True)
    notes(s, "Message central : la qualité du modèle est plafonnée par la chaîne. "
             "Les six étapes partagent un seul état de session et des artefacts "
             "vérifiables — c'est ce qui rend le résultat défendable.")


def s03_team(prs):
    s = new_slide(prs)
    txt(s, 76, 48, 640, 116, [
        "Quatre rôles,",
        ["un seul pipeline", (".", {"c": ACCENT})],
    ], size=56, color=INK, weight=620, line=1.0)
    txt(s, 774, 56, 430, 90,
        "Chacun possède un étage du produit. Les contrats — services, artefacts, "
        "templates — permettent de les assembler sans se marcher dessus.",
        size=16.5, color=INK2, line=1.48)

    members = [
        ("01", "Yassir Ayadi", "Architecture · Interface · Documentation",
         "Shell Django, design system, navigation, documentation intégrée et "
         "gestion des rôles.", "templates/\naccounts · docs_tutorials\nlayouts/_ui_head"),
        ("02", "Yassir Hannaoui", "Ingestion · Prétraitement",
         "Lecture multi-format, profilage automatique, pipeline ajusté sur le "
         "train uniquement.", "datasets\npreprocessing\nprepared.joblib"),
        ("03", "Achraf Leklib", "EDA · Visualisations",
         "Statistiques, distributions, corrélations, matrices de dispersion et "
         "export PNG des figures.", "eda\nPlotly\nfigures 2×"),
        ("04", "Abajja Mohammed", "Moteur ML · Évaluation · Export",
         "Registre d'algorithmes, leaderboard, diagnostics et inférence sur "
         "pipeline autonome.", "ml_engine\nmodel_viz\nexport_inference"),
    ]
    hline(s, 76, 196, 1128, LINE)
    for i, (n, name, role, desc, mods) in enumerate(members):
        x = 76 + i * 282
        if i:
            vline(s, x, 208, 224, LINE2)
        txt(s, x + (18 if i else 0), 214, 26, 14, n, size=10, color=ACCENT, weight=600)
        txt(s, x + (18 if i else 0), 232, 250, 24, name, size=18, color=INK, weight=600)
        micro(s, x + (18 if i else 0), 262, 250, role, size=8.5, spc=60)
        txt(s, x + (18 if i else 0), 284, 244, 60, desc, size=12, color=INK2, line=1.52)
        txt(s, x + (18 if i else 0), 352, 244, 60, mods, size=9.5, color=INK3,
            line=1.7, mono=True)

    micro(s, 76, 560, 400, "Propriété des étapes")
    hline(s, 76, 584, 1128, LINE)
    own = [("Données", "Y. Hannaoui"), ("Exploration", "A. Leklib"),
           ("Prétraitement", "Y. Hannaoui"), ("Entraînement", "A. Mohammed"),
           ("Diagnostics", "A. Mohammed"), ("Export", "A. Mohammed")]
    for i, (step, who) in enumerate(own):
        x = 76 + i * 188
        txt(s, x, 598, 176, 18, step, size=11.5, color=INK, weight=600)
        micro(s, x, 620, 176, who, size=9)

    footer(s, "Équipe · ML Studio", 3)
    notes(s, "Répartition : un propriétaire par étage, des contrats explicites "
             "(services + artefacts) plutôt que du code partagé. Insister sur le "
             "fait que chaque personne peut présenter sa partie avec des preuves.")


def s04_arch(prs):
    s = new_slide(prs, dark=True)
    txt(s, 76, 48, 700, 85, [
        "Neuf apps.",
        ["Un contrat entre chaque", (".", {"c": ACCENT})],
    ], size=52, color=DINK, weight=620, line=1.02)
    txt(s, 874, 56, 330, 90,
        "Une vue ne lit jamais un CSV. Le moteur ne refait jamais le prétraitement. "
        "Chaque module expose des services et laisse des artefacts derrière lui.",
        size=14.5, color=DINK2, line=1.48)

    def layer(y, label, rows, hot=()):
        hline(s, 76, y, 720, DLINE)
        micro(s, 76, y + 11, 86, label, dark=True, size=8.5, spc=60)
        for r, boxes in enumerate(rows):
            bx = 172
            for b in boxes:
                bw = 18 + len(b) * 5.3
                sh = rect(s, bx, y + 8 + r * 36, bw, 24,
                          fill=C("241E1B") if b in hot else None,
                          line=ACCENT if b in hot else DLINE)
                tf = sh.text_frame
                tf.word_wrap = False
                tf.margin_left = tf.margin_right = 0
                tf.margin_top = tf.margin_bottom = 0
                tf.vertical_anchor = MSO_ANCHOR.MIDDLE
                p = tf.paragraphs[0]
                p.alignment = PP_ALIGN.CENTER
                run = p.add_run()
                run.text = b
                run.font.name = FONT
                run.font.size = F(10)
                run.font.color.rgb = DINK if b in hot else DINK2
                bx += bw + 6

    layer(176, "Interface", [["Templates Django", "HTMX", "Alpine", "Plotly",
                              "Tailwind + Basecoat"]])
    layer(248, "Métier", [["datasets", "eda", "preprocessing", "ml_engine",
                           "model_viz", "export_inference"],
                          ["docs_tutorials", "accounts", "core"]],
          hot={"datasets", "eda", "preprocessing", "ml_engine", "model_viz",
               "export_inference"})
    layer(348, "Persistance", [["SQLite · modèles", "media/projects/<uuid>",
                                "joblib", "JSON", "PDF"]])

    contracts = [
        ("Le CSV s'arrête à l'ingestion",
         "Les matrices préparées sont le seul point d'entrée du moteur.", False),
        ("prepared.joblib fait foi",
         "X_train, X_test, cibles, noms de colonnes et classes.", True),
        ("latest_model.joblib alimente la suite",
         "Diagnostics et inférence relisent le même artefact.", True),
        ("Supprimer nettoie tout",
         "Un signal post_delete retire fichiers et artefacts.", False),
    ]
    cy = 168
    for title, desc, mono_title in contracts:
        hline(s, 844, cy, 360, DLINE)
        txt(s, 844, cy + 14, 360, 20, title, size=12, color=DINK, weight=600,
            mono=mono_title)
        txt(s, 844, cy + 34, 360, 40, desc, size=11, color=DINK2, line=1.45)
        cy += 64

    hline(s, 76, 566, 1128, DLINE)
    for i, (n, lab) in enumerate([
            ("9", "apps Django"), ("11", "algorithmes au registre"),
            ("3", "artefacts clés par projet"), ("0", "duplication de pipeline")]):
        x = 76 + i * 282
        txt(s, x, 578, 260, 60, n, size=42, color=DINK, weight=650, line=1.0)
        txt(s, x, 626, 250, 20, lab, size=10.5, color=DINK3)
        if i:
            vline(s, x - 22, 582, 66, DLINE)

    footer(s, "Architecture · ML Studio", 4, dark=True)
    notes(s, "Neuf apps Django, un contrat explicite entre elles : le CSV s'arrête "
             "à l'ingestion, prepared.joblib fait foi, latest_model.joblib alimente "
             "diagnostics et inférence. Aucune duplication de pipeline.")


def s05_design(prs):
    s = new_slide(prs)
    txt(s, 76, 48, 660, 100, [
        "Une console,",
        ["pas un formulaire", (".", {"c": ACCENT})],
    ], size=54, color=INK, weight=620, line=1.0)
    txt(s, 750, 56, 454, 90,
        "Un seul langage visuel du premier écran au dernier rapport : papier chaud, "
        "encre profonde, un rouge qui ne sert qu'à l'action.",
        size=16.5, color=INK2, line=1.48)

    micro(s, 76, 176, 300, "Jetons de couleur")
    swatches = [(PAPER, INK2, "Papier", "#F3EEE4", INK3),
                (ACCENT, C("FFFFFF"), "Laque", "#B8323C", C("FFFFFF")),
                (DARK, DINK2, "Encre", "#14110E", DINK)]
    for i, (bg, fg, name, hexa, hexc) in enumerate(swatches):
        x = 76 + i * 220
        rect(s, x, 194, 210, 106, bg, LINE)
        txt(s, x + 10, 202, 180, 12, name.upper(), size=8.5, color=fg, weight=600)
        txt(s, x + 10, 276, 190, 14, hexa, size=9.5, color=hexc, mono=True)

    hline(s, 76, 336, 652, LINE)
    specs = [
        ("Inter · 600", 35, 600, "titres · −3,5 %"),
        ("Inter · 500", 17, 500, "corps · 15–19 px"),
        ("MICRO · 10", 12, 600, "labels · +14 %"),
        ("0,8268 · 1 221 ms", 17, 400, "tabular-nums"),
    ]
    for i, (sample, size, weight, lab) in enumerate(specs):
        y = 336 + i * 38
        hline(s, 76, y, 652, LINE2)
        txt(s, 76, y + 8, 420, 30, sample, size=size, color=INK, weight=weight,
            line=1.0)
        txt(s, 500, y + 12, 228, 16, lab, size=9.5, color=INK3, mono=True,
            align=PP_ALIGN.RIGHT)

    # mini product card
    card = rect(s, 784, 176, 420, 300, CARD, CARD_LINE, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    card.adjustments[0] = 0.06
    txt(s, 804, 196, 240, 22, "Vue d'ensemble", size=15, color=DINK, weight=600)
    txt(s, 804, 218, 240, 16, "Titanic · 891 × 12", size=10, color=DINK3)
    badge = rect(s, 1082, 192, 104, 24, line=DLINE, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    badge.adjustments[0] = 0.5
    txt(s, 1082, 197, 104, 14, "Classification", size=9, color=DINK, align=PP_ALIGN.CENTER)
    hline(s, 784, 240, 420, CARD_LINE)

    rows = [("Données importées", "891 × 12", GREEN), ("Prétraitement", "12 features", GREEN),
            ("Entraînement", "À lancer", ACCENT)]
    for i, (lab, val, col) in enumerate(rows):
        y = 254 + i * 40
        rect(s, 806, y + 6, 7, 7, col, shape=MSO_SHAPE.OVAL)
        txt(s, 822, y, 200, 18, lab, size=11.5, color=DINK)
        txt(s, 1040, y + 2, 144, 16, val, size=9.5, color=DINK3, align=PP_ALIGN.RIGHT)
        if i < 2:
            hline(s, 784, y + 36, 420, CARD_LINE2)

    rect(s, 804, 382, 380, 4, CARD_LINE)
    rect(s, 804, 382, 236, 4, ACCENT)
    btn = rect(s, 804, 400, 156, 28, ACCENT, shape=MSO_SHAPE.ROUNDED_RECTANGLE)
    btn.adjustments[0] = 0.12
    txt(s, 804, 407, 156, 14, "Lancer l'entraînement", size=10.5, color=C("FFF8F2"),
        weight=600, align=PP_ALIGN.CENTER)
    txt(s, 1090, 408, 94, 14, "2 / 6 étapes", size=10, color=GREEN, mono=True,
        align=PP_ALIGN.RIGHT)

    hline(s, 76, 548, 1128, LINE)
    principles = [
        ("Le rouge est une action", "Primaire, jamais décoratif. Le reste de l'écran reste calme."),
        ("Les chiffres sont tabulaires", "Les colonnes s'alignent, les scores se comparent d'un regard."),
        ("Chaque écran explique", "Formules, hypothèses et provenance des figures sont dans l'interface."),
    ]
    for i, (title, body) in enumerate(principles):
        x = 76 + i * 376
        if i:
            vline(s, x - 24, 560, 96, LINE2)
        txt(s, x, 562, 350, 18, title, size=13, color=INK, weight=600)
        txt(s, x, 584, 340, 46, body, size=11.5, color=INK2, line=1.45)

    footer(s, "Système de design · ML Studio", 5)
    notes(s, "Le design n'est pas décoratif : un seul langage visuel, le rouge "
             "réservé à l'action, les chiffres tabulaires pour comparer les scores, "
             "et chaque écran qui explique ce qu'il montre.")


def s06_ingestion(prs):
    s = new_slide(prs, dark=True)
    txt(s, 76, 48, 680, 100, [
        "Lire sans",
        ["supposer", (".", {"c": ACCENT})],
    ], size=56, color=DINK, weight=620, line=1.0)
    txt(s, 774, 56, 430, 90,
        "Le fichier passe même quand il sort d'Excel en français : cp1252, "
        "points-virgules, « ? » pour les valeurs manquantes.",
        size=15, color=DINK2, line=1.48)

    fig = [("6", "formats · CSV, TSV, TXT, JSON, XLSX, XLS"),
           ("3", "encodages · utf-8-sig, cp1252, latin-1"),
           ("50", "Mo maximum · fichier ou URL"),
           ("12", "colonnes profilées automatiquement")]
    for i, (n, lab) in enumerate(fig):
        x = 76 + (i % 2) * 337
        y = 214 + (i // 2) * 86
        txt(s, x, y, 300, 52, n, size=42, color=DINK, weight=650, line=1.0)
        txt(s, x, y + 52, 320, 32, lab, size=10.5, color=DINK3, line=1.4)

    hline(s, 76, 392, 674, DLINE)
    micro(s, 76, 404, 400, "Profil avant calcul", dark=True)
    txt(s, 76, 424, 650, 60,
        "Type détecté, complétude, cardinalité, valeurs extrêmes, colonnes "
        "identifiantes et cible suggérée. L'utilisateur voit les trous avant "
        "que le premier modèle ne les apprenne.",
        size=13, color=DINK2, line=1.55)

    chips(s, 76, 512, 640,
          ["URL GitHub → lien brut", "Réseau privé refusé", "Démo Titanic incluse"],
          dark=True)

    picture(s, "02b-quality.png", 806, 214, 398, 392, border=DLINE)
    caption(s, 806, 618, "Titanic · 891 × 12 · 866 cellules manquantes",
            "capture app", dark=True)

    footer(s, "Ingestion · ML Studio", 6, dark=True)
    notes(s, "Ingestion tolérante : six formats, trois encodages, séparateur "
             "détecté, 50 Mo max, URL publique uniquement (SSRF bloqué). Le "
             "profil arrive avant tout calcul : l'utilisateur voit les trous.")


def s07_eda(prs):
    s = new_slide(prs)
    txt(s, 76, 48, 700, 100, [
        "Les données parlent",
        ["avant le modèle", (".", {"c": ACCENT})],
    ], size=54, color=INK, weight=620, line=1.0)
    txt(s, 774, 56, 430, 90,
        "Six variables numériques, trois colonnes trouées, une cible déséquilibrée. "
        "L'exploration transforme ces constats en décisions de prétraitement.",
        size=15, color=INK2, line=1.48)

    picture(s, "03-eda-correlation.png", 76, 222, 672, 404)
    caption(s, 76, 638, "Matrice de Pearson · 6 variables numériques", "capture app")

    findings = [
        ("−0,55", "Pclass ↔ Fare",
         "La classe sociale structure le prix. Colinéarité à surveiller pour les "
         "modèles linéaires."),
        ("+0,26", "Fare ↔ Survived", "Le prix reste un signal de survie, mais faible seul."),
        ("3", "colonnes incomplètes", "Cabin 77,1 % · Age 19,9 % · Embarked 0,2 %."),
    ]
    for i, (n, head, body) in enumerate(findings):
        y = 222 + i * 74
        hline(s, 798, y, 406, LINE if i == 0 else LINE2)
        txt(s, 798, y + 12, 100, 40, n, size=28, color=INK, weight=650, line=1.0)
        txt(s, 900, y + 14, 304, 60, [[(head, {"b": True, "c": INK})], body],
            size=12.5, color=INK2, line=1.45)

    hline(s, 798, 452, 406, LINE)
    micro(s, 798, 464, 400, "Équilibre des classes")
    rect(s, 798, 486, 406, 8, LINE2)
    rect(s, 798, 486, 250, 8, ACCENT)
    txt(s, 798, 500, 200, 16, "549 · 61,6 %", size=10, color=INK3)
    txt(s, 1004, 500, 200, 16, "342 · 38,4 %", size=10, color=INK3,
        align=PP_ALIGN.RIGHT)

    footer(s, "Exploration · ML Studio", 7)
    notes(s, "L'EDA n'est pas une galerie de graphiques : corrélation Pclass/Fare, "
             "trois colonnes incomplètes, classes 61,6/38,4. Chaque constat devient "
             "une décision de prétraitement (imputation, encodage, stratification).")


def s08_preprocessing(prs):
    s = new_slide(prs, dark=True)
    txt(s, 76, 48, 690, 130, [
        "Le test ne doit",
        "jamais influencer",
        ["le train", (".", {"c": ACCENT})],
    ], size=54, color=DINK, weight=620, line=1.02)
    txt(s, 774, 56, 430, 100,
        "Le découpage arrive avant tout calcul. Imputation, encodage, bornes IQR et "
        "normalisation sont ajustés sur le train, puis appliqués au test.",
        size=15, color=DINK2, line=1.48)

    micro(s, 76, 224, 400, "Dataset nettoyé · 891 lignes", dark=True)
    rect(s, 76, 244, 580, 122, ACCENT)
    txt(s, 96, 272, 320, 44, "Train · 712", size=34, color=C("FFFFFF"), weight=650, line=1.1)
    txt(s, 96, 320, 320, 16, "80 % · apprend", size=9, color=C("FFFFFF"), weight=600)
    rect(s, 660, 244, 142, 122, line=DLINE)
    txt(s, 678, 278, 120, 36, "Test · 179", size=24, color=DINK, weight=650, line=1.1)
    txt(s, 678, 320, 120, 16, "20 %", size=9, color=DINK2, weight=600)

    hline(s, 76, 382, 726, DLINE)
    txt(s, 76, 394, 350, 18, "fit_transform — apprend", size=12, color=DINK, weight=600)
    txt(s, 76, 414, 340, 40, "moyennes · modes · bornes IQR · paramètres du scaler",
        size=11.5, color=DINK2, line=1.45)
    vline(s, 440, 394, 62, DLINE)
    txt(s, 460, 394, 340, 18, "transform — applique", size=12, color=DINK, weight=600)
    txt(s, 460, 414, 340, 40, "mêmes paramètres, sans jamais réapprendre",
        size=11.5, color=DINK2, line=1.45)

    stats = [("7 → 10", "variables brutes → encodées"), ("3", "artefacts persistés"),
             ("0", "ligne de test utilisée pour le fit"), ("0", "fuite silencieuse")]
    hline(s, 76, 470, 726, DLINE)
    for i, (n, lab) in enumerate(stats):
        x = 76 + i * 182
        txt(s, x, 482, 175, 46, n, size=33, color=DINK, weight=650, line=1.0)
        txt(s, x, 524, 170, 40, lab, size=10, color=DINK3, line=1.4)
        if i:
            vline(s, x - 14, 486, 62, DLINE)

    txt(s, 76, 578, 726, 30,
        "test_scaler_statistics_come_from_the_training_split",
        size=11, color=DINK2, mono=True)

    picture(s, "04-preprocessing-pipeline.png", 854, 200, 350, 388, border=DLINE)
    caption(s, 854, 598, "Dernier pipeline · train 712 × 10 · test 179 × 10",
            "capture app", dark=True)

    footer(s, "Prétraitement · ML Studio", 8, dark=True)
    notes(s, "Point technique le plus important : split avant tout calcul, "
             "fit_transform sur le train, transform sur le test, aucun refit. "
             "Trois artefacts persistés, zéro fuite. C'est testé unitairement.")


def s09_engine(prs):
    s = new_slide(prs)
    txt(s, 76, 48, 690, 100, [
        "Onze algorithmes,",
        ["un seul banc d'essai", (".", {"c": ACCENT})],
    ], size=52, color=INK, weight=620, line=1.0)
    txt(s, 774, 56, 430, 90,
        "Un registre commun, des hyperparamètres validés, une validation croisée "
        "K-Fold et un classement qui ordonne chaque run — sans quitter l'interface.",
        size=15, color=INK2, line=1.48)

    picture(s, "05-leaderboard.png", 76, 190, 936, 324, border=DARK)
    caption(s, 76, 524, "4 modèles · champion Forêt Aléatoire · 0,8268",
            "capture app · Titanic")

    hline(s, 76, 566, 1128, LINE)
    for i, (n, lab) in enumerate([
            ("11", "algorithmes · 7 compatibles classification"),
            ("5", "plis de validation croisée"),
            ("0,8268", "score test du champion"),
            ("1,22", "seconde d'entraînement")]):
        x = 76 + i * 282
        txt(s, x, 578, 265, 46, n, size=40, color=INK, weight=650, line=1.0)
        txt(s, x, 626, 255, 30, lab, size=10.5, color=INK3, line=1.4)
        if i:
            vline(s, x - 22, 582, 62, LINE2)

    footer(s, "Moteur ML · ML Studio", 9)
    notes(s, "Onze algorithmes derrière un registre commun : même API, mêmes "
             "hyperparamètres exposés, mêmes métriques. Le leaderboard classe les "
             "runs ; ici Random Forest gagne à 0,8268 en 1,22 s.")


def s10_diagnostics(prs):
    s = new_slide(prs, dark=True)
    txt(s, 76, 48, 690, 100, [
        "Pas un score.",
        ["Des preuves", (".", {"c": ACCENT})],
    ], size=54, color=DINK, weight=620, line=1.0)
    txt(s, 774, 56, 430, 100,
        "Matrice de confusion, courbes ROC et précision-rappel, importance des "
        "variables, projection PCA : le diagnostic montre où le modèle se trompe.",
        size=15, color=DINK2, line=1.48)

    picture(s, "06-confusion-matrix.png", 76, 214, 694, 394, border=DLINE)
    caption(s, 76, 618, "179 observations de test · 31 erreurs", "capture app", dark=True)

    txt(s, 818, 212, 340, 74, "82,7 %", size=55.5, color=ACCENT, weight=650, line=1.0)
    micro(s, 818, 278, 340, "exactitude sur le test", dark=True)

    metrics = [("0,839", "ROC-AUC"), ("0,824", "F1-score"),
               ("90,0 %", "rappel · classe 0"), ("71,0 %", "rappel · classe 1")]
    hline(s, 818, 306, 386, DLINE)
    vline(s, 1011, 306, 140, DLINE)
    hline(s, 818, 380, 386, DLINE)
    for i, (n, lab) in enumerate(metrics):
        x = 818 + (i % 2) * 193 + (18 if i % 2 else 0)
        y = 316 + (i // 2) * 76
        txt(s, x, y, 170, 30, n, size=25, color=DINK, weight=650, line=1.0)
        micro(s, x, y + 32, 170, lab, dark=True)

    txt(s, 818, 452, 370, 60,
        [[("Le modèle rate ", {}), ("20 survivants sur 69", {"b": True, "c": DINK}),
          (". C'est visible, chiffré, et discutable — pas caché derrière une "
           "moyenne.", {})]],
        size=12, color=DINK2, line=1.55)

    footer(s, "Diagnostics · ML Studio", 10, dark=True)
    notes(s, "Un score seul ne dit rien. 82,7 % d'exactitude cache 20 survivants "
             "manqués sur 69 : rappel classe 1 à 71 %. C'est chiffré et discutable, "
             "pas noyé dans une moyenne.")


def s11_export(prs):
    s = new_slide(prs)
    txt(s, 76, 48, 690, 100, [
        "Le modèle quitte",
        ["l'atelier", (".", {"c": ACCENT})],
    ], size=52, color=INK, weight=620, line=1.0)
    txt(s, 774, 56, 430, 100,
        "Pipeline scikit-learn autonome, prédictions du jeu de test, rapport d'audit "
        "PDF et bac à sable d'inférence : tout est reproductible hors de l'interface.",
        size=15, color=INK2, line=1.48)

    picture(s, "07-inference-result.png", 76, 196, 414, 342)
    caption(s, 76, 548, "Bac à sable · probabilité 99,67 %", "capture app")

    artifacts = [
        ("pipeline.joblib", "ColumnTransformer + modèle, prêt pour predict()."),
        ("predictions.csv", "Le jeu de test scoré, avec probabilités et classes."),
        ("rapport.pdf", "Audit complet : métriques, matrice, hyperparamètres."),
    ]
    hline(s, 546, 196, 658, LINE)
    for i, (name, desc) in enumerate(artifacts):
        y = 196 + i * 50
        hline(s, 546, y + 50, 658, LINE2)
        txt(s, 546, y + 14, 160, 18, name, size=11.5, color=INK, weight=600, mono=True)
        txt(s, 706, y + 14, 498, 20, desc, size=12, color=INK2)

    rect(s, 546, 352, 658, 104, DARK)
    txt(s, 566, 368, 620, 76, [
        [("import", {"c": C("E8858C")}), (" joblib", {})],
        [("pipeline = joblib.load(", {}), ('"pipeline.joblib"', {"c": DINK2}), (")", {})],
        [("pipeline.predict(df)", {}), ("  # aucun refit", {"c": C("8B8173")})],
    ], size=12, color=C("EFE7D9"), line=1.9, mono=True)
    txt(s, 546, 468, 658, 40,
        "Le CSV n'est jamais relu. Le prétraitement voyage avec le modèle.",
        size=11.5, color=INK3, line=1.5)

    hline(s, 76, 566, 1128, LINE)
    for i, (n, lab) in enumerate([
            ("1", "pipeline autonome"), ("3", "sorties · joblib, CSV, PDF"),
            ("179", "lignes de test scorées"), ("0", "refit à l'inférence")]):
        x = 76 + i * 282
        txt(s, x, 578, 265, 46, n, size=40, color=INK, weight=650, line=1.0)
        txt(s, x, 626, 255, 20, lab, size=10.5, color=INK3)
        if i:
            vline(s, x - 22, 582, 62, LINE2)

    footer(s, "Export & inférence · ML Studio", 11)
    notes(s, "Le livrable n'est pas un notebook : un pipeline joblib autonome, un "
             "CSV de prédictions, un rapport PDF et un bac à sable d'inférence. "
             "Aucun refit au moment de prédire.")


def s12_rbac(prs):
    s = new_slide(prs, dark=True)
    txt(s, 76, 48, 690, 100, [
        "Chaque geste",
        ["est tracé", (".", {"c": ACCENT})],
    ], size=52, color=DINK, weight=620, line=1.0)
    txt(s, 774, 56, 430, 100,
        "Deux rôles, un journal d'activité, des garde-fous aux frontières : "
        "l'atelier reste un espace de travail, pas un bac à sable ouvert.",
        size=15, color=DINK2, line=1.48)

    tx = 76
    col_x = [tx + 491, tx + 567, tx + 643]
    micro(s, tx, 192, 400, "Capacité", dark=True)
    for i, lab in enumerate(["Anonyme", "Membre", "Admin"]):
        txt(s, col_x[i], 192, 76, 12, lab.upper(), size=9, color=DINK3, weight=600,
            align=PP_ALIGN.CENTER)
    hline(s, tx, 214, 719, DLINE)

    rights = [
        (True, True, True), (False, True, True), (False, True, True),
        (False, False, True), (False, False, True),
    ]
    labels = ["Accueil public & connexion", "Espace de travail, datasets, EDA",
              "Entraîner, diagnostiquer, exporter", "Gérer les utilisateurs et les rôles",
              "Journal d'activité de la plateforme"]
    for i, (lab, perm) in enumerate(zip(labels, rights)):
        y = 226 + i * 44
        txt(s, tx, y, 480, 20, lab, size=11.5, color=DINK, weight=600)
        for j, ok in enumerate(perm):
            txt(s, col_x[j], y, 76, 16, "●" if ok else "—", size=11 if ok else 10,
                color=C("6FA08A") if ok else C("5B5248"), mono=ok,
                align=PP_ALIGN.CENTER)
        hline(s, tx, y + 38, 719, DLINE)

    txt(s, 76, 456, 700, 40,
        [[("Rôles : ", {}), ("Administrateur Plateforme", {"b": True, "c": DINK2}),
          (" et ", {}), ("Data Scientist / Membre", {"b": True, "c": DINK2}),
          (". Le rôle administrateur suit is_staff / is_superuser.", {})]],
        size=11.5, color=DINK3, line=1.5)
    txt(s, 76, 500, 560, 60, [
        "L'administration est un rôle,",
        ["pas un écran caché", (".", {"c": ACCENT})],
    ], size=22, color=DINK, weight=600, line=1.32)

    micro(s, 849, 192, 355, "Garde-fous", dark=True)
    chips(s, 849, 218, 355,
          ["CSRF sur chaque POST", "Sessions HttpOnly", "Mots de passe hachés",
           "@admin_required", "URL privées refusées", "Redirections internes bloquées",
           "50 Mo max", "Artefacts purgés"], dark=True, hot=("CSRF sur chaque POST",))
    txt(s, 849, 340, 355, 80,
        "L'import par URL refuse les adresses locales et les redirections vers le "
        "réseau interne. La suppression d'un dataset déclenche le nettoyage de ses "
        "fichiers.", size=11.5, color=DINK2, line=1.55)

    micro(s, 76, 580, 500, "Journalisé dans UserActivityLog", dark=True)
    hline(s, 76, 604, 1128, DLINE)
    audit = [("Connexion", "LOGIN"), ("Déconnexion", "LOGOUT"),
             ("Import", "UPLOAD_DATASET"), ("Entraînement", "TRAIN_MODEL"),
             ("Rapport", "EXPORT_REPORT"), ("Suppression", "DELETE_DATASET")]
    for i, (lab, code) in enumerate(audit):
        x = 76 + i * 188
        txt(s, x, 614, 180, 18, lab, size=10, color=DINK2, weight=600)
        txt(s, x, 632, 180, 16, code, size=9, color=DINK3, mono=True)

    footer(s, "Rôles & sécurité · ML Studio", 12, dark=True)
    notes(s, "Sécurité visible : deux rôles, CSRF sur chaque POST, sessions "
             "HttpOnly, SSRF bloqué, artefacts purgés à la suppression, et un "
             "journal UserActivityLog pour chaque action sensible.")


def s13_quality(prs):
    s = new_slide(prs)
    micro(s, 76, 44, 400, "Qualité logicielle")
    txt(s, 76, 62, 820, 120, [["238 tests", (".", {"c": ACCENT})]],
        size=88.5, color=INK, weight=620, line=0.86)
    txt(s, 1000, 108, 204, 40, "0 échec", size=25.5, color=INK, weight=650,
        align=PP_ALIGN.RIGHT)
    micro(s, 1004, 150, 200, "365 s d'exécution")

    txt(s, 76, 196, 760, 50,
        "Neuf apps, neuf suites. Chaque test décrit un comportement qui casserait "
        "la plateforme — pas une ligne de code à couvrir.",
        size=15, color=INK2, line=1.45)

    bars = [("EDA", 58, 100), ("Preprocessing", 51, 88), ("Accounts", 34, 59),
            ("Datasets", 30, 52), ("Model_viz", 23, 40), ("Export", 17, 29),
            ("ML engine", 11, 19), ("Docs", 9, 16), ("Core", 5, 9),
            ("Total", 238, 100)]
    col2row = [72, 56, 38, 22]
    for i, (lab, val, pct) in enumerate(bars):
        col = 0 if i < 5 else 1
        r = i if i < 5 else i - 5
        x = 76 + col * 392
        y = 262 + r * 30
        txt(s, x, y, 100, 16, lab, size=10.5, color=INK3)
        hw = 216 if col == 0 else (192 if r < 4 else 196)
        rect(s, x + 108, y + 6, hw, 5, LINE2)
        rect(s, x + 108, y + 6, int(hw * pct / 100), 5, ACCENT if lab != "Total" else INK)
        txt(s, x + 108 + hw, y, 30, 16, str(val), size=10.5, color=INK2,
            align=PP_ALIGN.RIGHT)
        hline(s, x, y + 22, hw + 138 if col == 0 else 196 + 130, LINE2)

    hline(s, 856, 262, 332, LINE)
    checks = [("manage.py check", "0 issue · 0 silenced"),
              ("manage.py test", "238 trouvés · 238 OK"),
              ("Base de test", "isolée · détruite après run"),
              ("Front-end", "0 build Node · vendor statique")]
    for i, (head, sub) in enumerate(checks):
        y = 262 + i * 45
        txt(s, 856, y + 12, 332, 18, head, size=11.5, color=INK, mono=True)
        txt(s, 856, y + 30, 332, 16, sub, size=11, color=INK3)
        hline(s, 856, y + 44, 332, LINE2)

    hline(s, 76, 462, 1128, LINE)
    micro(s, 76, 476, 500, "Quelques garde-fous testés")
    left = ["test_reads_semicolon_separated_cp1252_file",
            "test_scaler_statistics_come_from_the_training_split",
            "test_unknown_categories_are_handled_at_inference_time",
            "test_deleting_a_dataset_removes_artifacts_and_models"]
    right = ["test_standard_user_cannot_access_admin_users",
             "test_all_11_algorithms_registered",
             "test_standalone_pipeline_creation_and_raw_prediction",
             "test_fit_curve_confidence_band_matches_the_textbook_formula"]
    for col, tests in enumerate([left, right]):
        x = 76 + col * 540
        for i, t in enumerate(tests):
            y = 496 + i * 40
            hline(s, x, y, 528, LINE2)
            txt(s, x, y + 10, 12, 16, "✓", size=9, color=ACCENT)
            txt(s, x + 18, y + 10, 510, 20, t, size=10.5, color=INK2, mono=True)

    footer(s, "Qualité · ML Studio", 13)
    notes(s, "238 tests, 0 échec, un par comportement qui casserait la plateforme. "
             "Les noms parlent d'eux-mêmes : cp1252, statistiques du scaler issues "
             "du train, catégories inconnues à l'inférence, suppression qui nettoie.")


def s14_docs(prs):
    s = new_slide(prs, dark=True)
    txt(s, 76, 48, 690, 100, [
        "La théorie,",
        ["dans l'atelier", (".", {"c": ACCENT})],
    ], size=52, color=DINK, weight=620, line=1.0)
    txt(s, 774, 56, 430, 100,
        "Dix fiches algorithmiques et trois tutoriels vivent dans le produit. "
        "Formules, hypothèses et hyperparamètres sont à un clic du banc d'essai.",
        size=15, color=DINK2, line=1.48)

    picture(s, "08-docs-formulas.png", 76, 190, 1128, 327, border=C("3A3330"))
    caption(s, 76, 527, "10 fiches · 11 choix du moteur · recherche Ctrl+K",
            "capture app", dark=True)

    hline(s, 76, 580, 1128, DLINE)
    for i, (n, lab) in enumerate([("10", "fiches théoriques"),
                                  ("3", "tutoriels guidés"),
                                  ("11", "choix du moteur couverts"),
                                  ("0", "changement de contexte")]):
        x = 76 + i * 282
        txt(s, x, 592, 265, 34, n, size=30, color=DINK, weight=650, line=1.0)
        micro(s, x, 632, 260, lab, dark=True)
        if i:
            vline(s, x - 22, 594, 56, DLINE)

    footer(s, "Documentation · ML Studio", 14, dark=True)
    notes(s, "La documentation est intégrée au produit : dix fiches avec formules "
             "KaTeX, trois tutoriels, recherche Ctrl+K. On n'apprend pas l'algorithme "
             "ailleurs — il est à un clic du bouton d'entraînement.")


def s15_closing(prs):
    s = new_slide(prs, dark=True)
    micro(s, 76, 52, 400, "Bilan", dark=True)
    txt(s, 76, 84, 900, 120, [
        "Un atelier.",
        ["Pas une démo", (".", {"c": ACCENT})],
    ], size=68, color=DINK, weight=620, line=1.02)

    hline(s, 76, 470, 1128, DLINE)
    takes = [
        ("La chaîne avant le score",
         "Chaque étape laisse un artefact vérifiable. Le modèle ne peut pas tricher "
         "sur ses entrées."),
        ("Des preuves, pas des promesses",
         "238 tests, un leaderboard réel, une matrice de confusion et un pipeline "
         "exportable."),
        ("Une interface qui explique",
         "Le produit montre ses trous, ses métriques et sa théorie au même endroit."),
    ]
    for i, (title, body) in enumerate(takes):
        x = 76 + i * 384
        txt(s, x, 486, 356, 20, title, size=13, color=DINK, weight=600)
        txt(s, x, 508, 350, 60, body, size=11.5, color=DINK2, line=1.5)

    hline(s, 76, 592, 1128, DLINE)
    micro(s, 76, 604, 400, "Groupe 4 · ML Studio", dark=True)
    txt(s, 76, 624, 660, 20,
        "Yassir Ayadi      Yassir Hannaoui      Achraf Leklib      Abajja Mohammed",
        size=11, color=DINK2)
    txt(s, 800, 626, 404, 18, "Démo en direct · /dashboard · merci", size=9.5,
        color=DINK3, align=PP_ALIGN.RIGHT)

    footer(s, "Bilan · ML Studio", 15, dark=True)
    notes(s, "Clôture : la chaîne avant le score, des preuves vérifiables, une "
             "interface qui explique. Passer la main à la démo en direct, puis "
             "répondre aux questions par artefact, pas par promesse.")


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    prs.core_properties.title = "ML Studio — De la donnée brute au modèle déployé"
    prs.core_properties.author = "Groupe 4 · ML Studio"
    prs.core_properties.subject = "Présentation de groupe · 15 diapositives"

    for build in (s01_cover, s02_thesis, s03_team, s04_arch, s05_design,
                  s06_ingestion, s07_eda, s08_preprocessing, s09_engine,
                  s10_diagnostics, s11_export, s12_rbac, s13_quality,
                  s14_docs, s15_closing):
        build(prs)

    prs.save(OUT)
    print(f"wrote {OUT} ({len(prs.slides._sldIdLst)} slides)")


if __name__ == "__main__":
    main()
