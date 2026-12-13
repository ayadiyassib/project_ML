# ML Studio — Design Contract

> **Read this before editing any template.** This file is the source of truth for colour, type, spacing, components, page structure, states, and copy. If a screen needs something not defined here, add it here first, then build it.

---

## 1. Product

**ML Studio** is a French-language, end-to-end machine-learning workspace for students. A user loads a dataset, explores it, preprocesses it without leakage, trains one of 11 algorithms, reads diagnostics, and exports the pipeline or runs a live prediction.

**The dashboard answers one question:** *Where is my project, and what do I do next?*

**The five-second test:** a new user can say “charge un dataset, puis prétraite, puis entraîne” after looking at the dashboard for five seconds.

**Audience:** students and instructors, on laptop and desktop, sometimes projected. They need clarity more than density.

**Stack:** Django templates, HTMX, Alpine.js, Plotly, KaTeX. UI components come from **Basecoat 1.4.5** (the vanilla shadcn/ui port) and **Tailwind CSS v4 browser**. No React, no Node runtime, no build step required to run the app.

---

## 2. Brand direction — “Lacquer Console”

Black lacquer, rice paper, one ume-red accent. A calm instrument panel, not a marketing page.

- **One accent.** Ume red is for the primary action, the active navigation item, focus rings, and one key data highlight. It is never a background wash, gradient, or decorative shape.
- **Flat surfaces.** Cards are separated by a 1px border and a small tone step. No shadows at rest. Shadows only on menus, popovers, dialogs.
- **Rounded, not sharp.** 10px controls, 14px cards, 18px panels. The old 1–6px radii are gone.
- **Quiet chrome.** The sidebar and topbar recede. Data and the next action lead.
- **No gradients, glows, glass, emoji, or decorative blobs.**
- **No icon-in-tinted-circle KPI cards.** Icons belong in navigation and buttons, not in statistics.
- **No tiny uppercase tracked labels.** Sentence case at a readable size.

---

## 3. Tokens

Defined once in `templates/layouts/_ui_head.html`. Never hardcode a hex value in a template.

### Dark (default)

| Token | Value | Use |
|---|---|---|
| `--background` | `#0B0A0A` | Page ground |
| `--foreground` | `#F3EDE2` | Primary text |
| `--card` | `#151312` | Card surface |
| `--card-foreground` | `#F3EDE2` | Card text |
| `--popover` | `#1B1817` | Menus, popovers, dialogs |
| `--popover-foreground` | `#F3EDE2` | Popover text |
| `--primary` | `#B8323C` | Primary action, active nav, key data |
| `--primary-foreground` | `#FFF8F2` | Text on primary |
| `--secondary` | `#241F1D` | Secondary buttons, wells |
| `--secondary-foreground` | `#E8E0D5` | Text on secondary |
| `--muted` | `#201D1B` | Muted wells, table headers |
| `--muted-foreground` | `#A69D92` | Secondary text, labels |
| `--accent` | `#2A2321` | Hover surface |
| `--accent-foreground` | `#F3EDE2` | Text on accent |
| `--destructive` | `#E5484D` | Destructive action, errors |
| `--border` | `#2A2624` | 1px borders, dividers |
| `--input` | `#332E2B` | Input borders |
| `--ring` | `#D14A54` | Focus ring |
| `--sidebar` | `#0F0D0C` | Sidebar ground |
| `--sidebar-foreground` | `#C9C1B4` | Sidebar text |
| `--sidebar-accent` | `#1E1A18` | Sidebar hover/active surface |
| `--sidebar-accent-foreground` | `#FFF8F2` | Sidebar active text |
| `--sidebar-border` | `#262220` | Sidebar border |
| `--success` | `#4E9A6A` | Success status |
| `--warning` | `#C99A4A` | Warning status |
| `--info` | `#6E93B8` | Informational status |

### Light

| Token | Value |
|---|---|
| `--background` | `#FAF7F0` |
| `--foreground` | `#171412` |
| `--card` | `#FFFFFF` |
| `--popover` | `#FFFFFF` |
| `--primary` | `#B8323C` |
| `--primary-foreground` | `#FFFFFF` |
| `--secondary` | `#F1ECE3` |
| `--muted` | `#F1ECE3` |
| `--muted-foreground` | `#6B6259` |
| `--accent` | `#EDE6DA` |
| `--border` | `#E4DCD0` |
| `--input` | `#D8CFC2` |
| `--ring` | `#B8323C` |
| `--sidebar` | `#F5F1E9` |
| `--sidebar-foreground` | `#4B443D` |
| `--sidebar-accent` | `#EDE6DA` |
| `--sidebar-accent-foreground` | `#171412` |
| `--sidebar-border` | `#E4DCD0` |

### Shape and spacing

| Token | Value |
|---|---|
| `--radius` | `0.625rem` (10px) |
| Card radius | 14px (`rounded-xl`) |
| Panel radius | 18px (`rounded-2xl`) |
| Page gutter | 24px mobile, 32px desktop |
| Section gap | 24px |
| Card padding | 20px, 24px on large screens |
| Grid gap | 16px / 20px |
| Sidebar width | 240px |
| Topbar height | 56px |
| Table row | 44px |
| Control height | 36px default, 32px small |

---

## 4. Typography

**One family: Geist.** Geist Mono only for code, IDs, and file paths. No serif.

| Role | Size | Weight | Notes |
|---|---|---|---|
| Page title (`h1`) | 24px / 1.2 | 600 | `tracking-tight`, sentence case |
| Card title | 15px / 1.4 | 600 | |
| Body | 14px / 1.5 | 400 | 60–75 characters per line |
| Label | 12px / 1.4 | 500 | Muted |
| Helper | 12px / 1.4 | 400 | Muted, never below 11px |
| Big number | 28px / 1.1 | 600 | `tabular-nums` |
| Small number | 16px / 1.3 | 500 | `tabular-nums` |

- Numbers use `font-variant-numeric: tabular-nums`.
- No all-caps labels. No `letter-spacing` beyond normal.
- One `h1` per page. Headings descend in order.

---

## 5. Shell

### Sidebar (240px)

- Brand mark + **ML Studio** at the top.
- Dataset switcher: active dataset name, `rows × cols`, status dot. If none: “Aucun dataset” + “Charger”.
- Groups, sentence case:
  - **Vue d’ensemble**
  - **Pipeline** — Données · Exploration · Prétraitement · Entraînement · Diagnostics · Export
  - **Ressources** — Documentation
  - **Administration** — Utilisateurs (staff only)
- Active item: `bg-sidebar-accent`, 2px red left edge, `text-sidebar-accent-foreground`.
- Completed pipeline steps: small check, muted text.
- Footer: avatar, name, role, dropdown (Profil · Thème · Réinitialiser · Déconnexion).
- Mobile: Basecoat overlay, triggered from the topbar. No desktop icon-collapse.

### Topbar (56px)

- Left: mobile menu trigger, breadcrumb `Workspace / <project>`.
- Right: Guide, theme toggle, user menu.
- **No stepper, no Reset, no Docs duplicates.** Pipeline context lives in the sidebar, the dashboard, and a slim progress strip on pipeline pages.

### Page header

Every page starts with:

```
<h1>Page title</h1>
<p>One sentence of context.</p>
[secondary action] [primary action]
```

No eyebrow pill above the title. Optional: a small `Étape 3 sur 6` line under the title, not a badge.

### Pipeline progress strip

On pipeline pages, under the header: six 4px segments, completed red/muted, current red, future border. Label: `Étape 3 sur 6 — Prétraitement`. No large stepper.

---

## 6. Components

Use Basecoat markup and classes. Do not re-implement these.

| Need | Component |
|---|---|
| Navigation shell | Basecoat Sidebar |
| Page section | Basecoat Card (`header`, content, `footer`, optional `card-action`) |
| Action | Basecoat Button (`data-variant="primary|secondary|outline|ghost|link|destructive"`, `data-size`) |
| Status | Basecoat Badge (`default|secondary|outline|destructive`) + status colour utilities |
| Data table | Basecoat Table. No zebra. Header 12px muted, sentence case. Numbers right-aligned, tabular. |
| Tabs | Basecoat Tabs or Alpine tabs styled as underline tabs on a 1px rule |
| Empty state | Basecoat Empty (`<section class="empty">`) with one clear action |
| Confirmation | Basecoat Alert Dialog |
| Menu | Basecoat Dropdown Menu |
| Mobile sidebar | Basecoat Sidebar overlay |
| Loading | Basecoat Skeleton / Spinner |
| Feedback | Basecoat Toast classes; keep the existing Alpine auto-dismiss and OOB swap |
| Long-form docs | Basecoat Typeset (`.typeset`) |
| Forms | Basecoat Input, Label, Select, Checkbox, Switch, Textarea |
| Progress | Basecoat Progress |
| Charts | Existing Plotly contract (`components/plotly_chart.html`) inside a Basecoat Card |

**Buttons:** one primary per screen. Secondary actions use outline/ghost. Destructive uses `destructive` + confirmation.

**Cards:** no shadows. `bg-card border border-border rounded-xl`. Header title + optional description + `card-action`. Content starts 20px below. No nested cards unless the inner block is a genuine well (use `bg-muted`).

**Tables:** wrap in a card; sticky header for long tables; horizontal scroll on mobile; no uppercase header bands.

**Forms:** label above input; helper text below; inline error; focus ring visible. No placeholder-only labels. Keep the existing `name` attributes and HTMX targets.

---

## 7. Dashboard blueprint

### No active dataset

```
Page header: Vue d'ensemble
             Commencez votre premier projet ML.

┌ Démarrer un projet ──────────────────────┬ Guide ─────────────────┐
│ 1 Chargez un dataset   [Charger]         │ 1. Importez            │
│ 2 Explorez les données                   │ 2. Prétraitez          │
│ 3 Entraînez un modèle                    │ 3. Entraînez           │
│ 4 Exportez                               │ 4. Exportez            │
│ [Charger un dataset] [Voir les exemples] │ [Documentation]        │
└──────────────────────────────────────────┴────────────────────────┘
```

Below the start card: one-click sample datasets (Iris, Titanic, California Housing, Wine) as outline buttons/forms. No KPI strip, no pipeline cards, no algorithm catalog.

### Active dataset

```
Page header: Vue d'ensemble        Titanic · 891 × 12 · Classification
                                   [Changer de dataset] [Continuer : Entraîner]

┌ Jeu de données │ Tâche          │ Prétraitement │ Modèle              ┐
│ Titanic        │ Classification │ Terminé       │ Random Forest 0.842 │
│ 891 × 12       │ cible: Survived│ 12 features   │                     │
├──────────────────────────────────┬───────────────────────────────────┤
│ Progression du pipeline          │ Prochaine étape                   │
│ ✓ 1 Données      Titanic.csv     │ Entraîner un modèle               │
│ ✓ 2 Exploration  12 variables    │ Le prétraitement est prêt.        │
│ ● 3 Prétraitement Terminé        │ [Entraîner un modèle →]           │
│ ○ 4 Entraînement  Aucun modèle   │                                   │
│ ○ 5 Diagnostics                  │ Besoin d'aide ?                   │
│ ○ 6 Export                       │ [Ouvrir la documentation]         │
│ 3/6 étapes terminées             │                                   │
└──────────────────────────────────┴───────────────────────────────────┘
```

Rules:
- Maximum **three blocks** after the header.
- The pipeline checklist is the largest block (2/3 width).
- The next-step card is 1/3 width, with one primary action.
- No admin stats, no algorithm catalog, no hero, no “11 algorithms” grid.
- If a model exists, the next step is “Voir les diagnostics” or “Exporter”; do not add a second dashboard table unless it answers the question.

---

## 8. Page blueprints

### Données (`/datasets/`)
- Header + actions.
- Empty: upload card (drag/drop, file input, URL), sample grid, recent datasets.
- Loaded: dataset summary card, 5-cell stat strip (rows, columns, completeness, duplicates, memory), column profile table (2/3), quality card (1/3), preview table.
- Keep `#preview-panel`, `x-ref`, upload/URL/sample forms.

### Exploration (`/eda/`)
- Header + 6-cell stat strip.
- Four tabs: Vue d’ensemble · Distributions · Corrélations · Nuages de points.
- Overview: insight card + chart cards; stats table.
- Keep Alpine `tab/go()` and `mlCharts.render()`.
- Keep all HTMX forms and panel IDs.

### Prétraitement (`/preprocessing/`)
- Header + progress strip.
- Two columns: form (2/3) and sticky summary/action (1/3).
- Three form sections in one card: Cible & variables · Valeurs manquantes · Encodage & découpage.
- Advanced options in `<details>`.
- Feature list as bordered rows, not nested cards.
- Keep `#prep-form`, `#id_target`, `#id_task_type`, `#feature-count`, `#select-all`, `#select-recommended`, `name="features"`.

### Entraînement (`/ml_engine/`)
- Header + progress strip.
- Left: configuration card (algorithm select, dynamic params, CV control, primary train button).
- Right: latest result card + leaderboard table.
- Keep `#main-deck`, `#params-container`, `#train-spinner`, `#algo_select`, `name="algo_key"`.
- Latest result: one big primary metric, secondary metrics in a divided strip, then per-class/interpretability details.

### Diagnostics (`/model_viz/`)
- Header + model summary + 4-cell stat strip.
- Chart grid; lazy HTMX placeholders as skeletons.
- Empty states: no dataset → Données; no preprocessing → Prétraitement; no model → Entraînement.
- Keep chart titles and `data-plotly` contract.

### Export (`/export_inference/`)
- Header + progress strip.
- Three flat action cards: `.joblib`, `.csv`, `.pdf`. One primary (joblib), two outline.
- Inference playground: form (1/2) + result (1/2).
- Code card with copy button.
- Keep `#prediction-result-card`, `#predict-spinner`, `field_<name>`, `x-ref="codeblock"`.
- Update the PDF template palette to match this contract.

### Documentation (`/docs/`)
- Header + two columns: sticky TOC (1/4), `.typeset` article (3/4).
- Keep KaTeX.
- Algorithm/tutorial cards use Basecoat Card + Badge.

### Auth
- Shared head, no sidebar.
- Centered Basecoat Card: brand, title, one-sentence description, form, footer link.
- Labels above inputs, no uppercase, no emoji.
- Keep form actions, `next`, live-check HTMX.

### Admin
- Header + platform stat strip (users, active, datasets, models, storage).
- Filter toolbar (search, role, status).
- Basecoat table + row actions + create-user dialog.
- Keep `#users-table-container`, `q/role/status`, HTMX actions.

### Landing
- Same tokens and type. One clear hero, one primary CTA.
- Show a real mini dashboard fragment built in HTML, not a fake grey skeleton.
- Three feature sections max. No gradient blobs.

---

## 9. States

Every block that can be empty, loading, or failed must have all three:

- **Empty:** what is missing, why, and one action. Keep the frame.
- **Loading:** Basecoat Skeleton or a spinner inside the block; never a blank card.
- **Error:** inline, next to the control that failed; includes the next step.
- **Zero:** print `0`, not a green “+0”. Missing values print `—`.

No fake data, no lorem ipsum, no invented percentages.

---

## 10. Charts

- One question per chart. One series per chart unless the chart is explicitly comparative.
- Use the existing Plotly theme in `apps/eda/theme.py`; update its surface/ink/grid tokens to this contract.
- Single-series charts use the ume accent. Multi-series charts use the validated categorical palette for identity only.
- Gridlines: 3–5 horizontal, 1px, `#2A2624` on dark. No vertical gridlines unless needed.
- No chart titles inside Plotly; the card header owns the title.
- No modebar until hover; no Plotly logo.
- Legends only for multiple series; 12px muted labels.
- Annotate the one event that matters.
- Charts must resize with the sidebar/mobile layout; `ml_charts.js` keeps the `data-plotly` contract.
- Update `static/js/ml_charts.js` for the new dark/light tokens and the Basecoat theme event.

---

## 11. Accessibility

- Skip link to `#main-content`.
- Visible `focus-visible` ring on every interactive element (`--ring`, 2px, 2px offset).
- Semantic HTML first: `<button>`, `<a>`, `<label>`, `<table>`.
- Icon-only buttons need `aria-label`.
- Form controls need labels and `autocomplete` where appropriate.
- `aria-current="page"` on the active nav item.
- Toasts use `aria-live="polite"`.
- Destructive actions need confirmation.
- `prefers-reduced-motion`: disable transforms/transitions, keep content.
- `color-scheme: dark` on the root; `theme-color` meta matches the page ground.
- Contrast: 4.5:1 for body text, 3:1 for large text and UI borders.
- Tables: `<th scope="col">`, numeric columns right-aligned.
- No `outline: none` without a replacement.

---

## 12. Copy

- French, sentence case, active voice.
- Name the action: “Charger un dataset”, “Appliquer le prétraitement”, “Entraîner le modèle”, “Télécharger le .joblib”.
- One sentence of context under a page title. No marketing.
- Remove: “SaaS”, “polyvalent”, “Master Machine Learning”, “écosystème 100% Python”, “plateforme end-to-end” from the app UI.
- Empty state: “Aucun dataset actif. Chargez un fichier ou choisissez un exemple.” + action.
- Errors include the fix: “Sélectionnez au moins une variable explicative.” not “Erreur.”
- No emoji. No exclamation marks. No “Oops”.

---

## 13. Do not

- No hardcoded hex values in templates. Use tokens.
- No gradients, glows, glass, backdrop blur, or decorative shapes.
- No serif display face.
- No 9px uppercase labels or `tracking-widest`.
- No icon-in-tinted-circle stat cards.
- No 6 large pipeline cards; use the checklist.
- No duplicate navigation (sidebar + topbar stepper).
- No admin supervision block on the dashboard.
- No algorithm catalog on the dashboard.
- No `transition: all`.
- No new dependency without updating this file.
- No React. No Node build required to run.

---

## 14. Implementation notes

- Basecoat: `static/vendor/basecoat/basecoat.cdn.min.css`, `all.min.js`, `typeset.cdn.min.css` (v1.4.5).
- Tailwind: `static/vendor/tailwindcss-browser.js` (v4.3.5), loaded after Basecoat. Theme mapping lives in `templates/layouts/_ui_head.html`.
- Shared head: `templates/layouts/_ui_head.html`. App shell: `templates/base.html`. Auth shell: `templates/layouts/auth_base.html`.
- App CSS: `static/css/app.css` for only what tokens/Basecoat cannot express (skip link, Plotly container, reduced motion, print).
- Keep the `data-plotly` + JSON script contract.
- Keep HTMX fragment IDs and form field names listed in the frontend inventory.
- Update `apps/core/tests.py` UI assertions to `data-testid`/ARIA semantics; do not delete behaviour tests.
- The uncommitted `% manq.` label in `templates/datasets/index.html` is intentional; preserve it.

---

## 15. QA checklist

Before calling a page done:

- [ ] One `h1`, one primary action, one clear empty state.
- [ ] No hardcoded hex in markup.
- [ ] No serif, no tiny uppercase labels.
- [ ] Cards use `bg-card border border-border rounded-xl`, no shadow.
- [ ] Numbers tabular and aligned.
- [ ] Focus ring visible on every control.
- [ ] Works at 1440, 768, 390 without horizontal scroll.
- [ ] Keyboard-only pass works.
- [ ] `prefers-reduced-motion` keeps content.
- [ ] Theme toggle works; both themes pass contrast.
- [ ] HTMX interactions still work; no console errors.
- [ ] Full flow: sample dataset → EDA → preprocessing → train → diagnostics → predict → export.
