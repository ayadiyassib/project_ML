/*
 * ML Studio — Plotly renderer shared by the EDA and diagnostics modules.
 *
 * Django embeds each figure as JSON in <script type="application/json" id="…">
 * next to a <div data-plotly="…">.  This script turns those into live Plotly
 * charts:
 *   - on page load, and after every HTMX swap (htmx:afterSettle);
 *   - only when the container is visible (charts inside a hidden Alpine tab
 *     are rendered when the tab opens, so they get the right width);
 *   - purged before HTMX replaces them (no leaked WebGL contexts);
 *   - resized with their container (sidebar collapse, window resize).
 */
(function () {
    "use strict";

    var CONFIG = {
        responsive: true,
        displaylogo: false,
        scrollZoom: false,
        modeBarButtonsToRemove: ["lasso2d", "autoScale2d", "toggleSpikelines", "hoverCompareCartesian"],
        toImageButtonOptions: { format: "png", scale: 2, filename: "ml-studio-chart" }
    };

    var observer = window.ResizeObserver
        ? new ResizeObserver(function (entries) {
            entries.forEach(function (entry) {
                var el = entry.target;
                if (el.dataset.rendered && el.offsetParent !== null && window.Plotly) {
                    window.Plotly.Plots.resize(el);
                }
            });
        })
        : null;

    function isVisible(el) {
        return el.offsetParent !== null && el.getClientRects().length > 0;
    }

    function isLightMode() {
        return document.documentElement.classList.contains("light") || !document.documentElement.classList.contains("dark");
    }

    var DARK_INK_SET = {
        "#f3ede2": "#18181B",
        "#c9c1b4": "#334155",
        "#9b9388": "#475569"
    };

    function normHex(c) {
        return typeof c === "string" ? c.trim().toLowerCase() : "";
    }

    function isAxisKey(k) {
        return /^[xy]axis\d*$/.test(k);
    }

    function snapshotDark(fig) {
        var traces = (fig.data || []).map(function (t) {
            return {
                textfontColor: t.textfont && t.textfont.color,
                markerColor: t.marker && typeof t.marker.color === "string" ? t.marker.color : null,
                markerLineColor: t.marker && t.marker.line && typeof t.marker.line.color === "string" ? t.marker.line.color : null,
                colorbarTitleColor: t.colorbar && t.colorbar.title && t.colorbar.title.font ? t.colorbar.title.font.color : null,
                colorbarTickColor: t.colorbar && t.colorbar.tickfont ? t.colorbar.tickfont.color : null
            };
        });
        var layout = fig.layout || {};
        var annotations = (layout.annotations || []).map(function (a) {
            return {
                fontColor: a.font && a.font.color,
                arrowColor: a.arrowcolor
            };
        });
        var shapes = (layout.shapes || []).map(function (s) {
            return {
                lineColor: s.line && s.line.color
            };
        });
        return { traces: traces, annotations: annotations, shapes: shapes };
    }

    function applyLightToFig(fig, snap, isLight) {
        var layout = fig.layout || {};
        layout.font = layout.font || {};
        layout.font.color = isLight ? "#334155" : "#c9c1b4";

        if (layout.hoverlabel) {
            layout.hoverlabel.bgcolor = isLight ? "#ffffff" : "#141312";
            layout.hoverlabel.bordercolor = isLight ? "#e2e8f0" : "#4f4a46";
            if (layout.hoverlabel.font) {
                layout.hoverlabel.font.color = isLight ? "#0f172a" : "#F3EDE2";
            }
        }
        if (layout.legend && layout.legend.font) {
            layout.legend.font.color = isLight ? "#475569" : "#c9c1b4";
        }

        Object.keys(layout).forEach(function (k) {
            if (isAxisKey(k) && layout[k]) {
                var ax = layout[k];
                ax.gridcolor = isLight ? "rgba(0, 0, 0, 0.07)" : "#2c2a28";
                ax.linecolor = isLight ? "rgba(0, 0, 0, 0.16)" : "#3a3633";
                ax.tickcolor = isLight ? "rgba(0, 0, 0, 0.16)" : "#3a3633";
                ax.zerolinecolor = isLight ? "rgba(0, 0, 0, 0.16)" : "#3a3633";
                if (ax.tickfont) { ax.tickfont.color = isLight ? "#64748b" : "#9B9388"; }
                if (ax.title && ax.title.font) { ax.title.font.color = isLight ? "#334155" : "#c9c1b4"; }
            }
        });

        if (Array.isArray(layout.annotations)) {
            layout.annotations.forEach(function (ann, idx) {
                var orig = snap.annotations[idx] || {};
                var darkFont = orig.fontColor || "#c9c1b4";
                var mapped = DARK_INK_SET[normHex(darkFont)];
                ann.font = ann.font || {};
                ann.font.color = isLight ? (mapped || "#334155") : darkFont;
                if (orig.arrowColor) {
                    ann.arrowcolor = isLight ? "#64748b" : orig.arrowColor;
                }
            });
        }

        if (Array.isArray(layout.shapes)) {
            layout.shapes.forEach(function (shp, idx) {
                var orig = snap.shapes[idx] || {};
                if (shp.line && orig.lineColor) {
                    var lc = normHex(orig.lineColor);
                    if (lc === "#f3ede2") {
                        shp.line.color = isLight ? "#18181B" : orig.lineColor;
                    } else if (lc === "#3a3633") {
                        shp.line.color = isLight ? "rgba(0, 0, 0, 0.18)" : orig.lineColor;
                    }
                }
            });
        }

        (fig.data || []).forEach(function (trace, idx) {
            var orig = snap.traces[idx] || {};
            if (trace.type !== "heatmap" && orig.textfontColor && DARK_INK_SET[normHex(orig.textfontColor)]) {
                trace.textfont = trace.textfont || {};
                trace.textfont.color = isLight ? DARK_INK_SET[normHex(orig.textfontColor)] : orig.textfontColor;
            }
            if (orig.markerColor && normHex(orig.markerColor) === "#f3ede2") {
                trace.marker = trace.marker || {};
                trace.marker.color = isLight ? "#18181B" : orig.markerColor;
            }
            if (orig.markerLineColor && normHex(orig.markerLineColor) === "#1b1918") {
                trace.marker = trace.marker || {};
                trace.marker.line = trace.marker.line || {};
                trace.marker.line.color = isLight ? "#ffffff" : orig.markerLineColor;
            }
            if (trace.colorbar) {
                if (orig.colorbarTitleColor && trace.colorbar.title && trace.colorbar.title.font) {
                    trace.colorbar.title.font.color = isLight ? "#334155" : orig.colorbarTitleColor;
                }
                if (orig.colorbarTickColor && trace.colorbar.tickfont) {
                    trace.colorbar.tickfont.color = isLight ? "#64748b" : orig.colorbarTickColor;
                }
            }
        });
    }

    function renderOne(el) {
        var source = document.getElementById(el.dataset.plotly);
        if (!source || !window.Plotly) { return; }
        try {
            var fig = JSON.parse(source.textContent);
            var snap = snapshotDark(fig);
            el._darkSnapshot = snap;
            el.dataset.rendered = "1";
            fig.layout = fig.layout || {};
            if (isLightMode()) {
                applyLightToFig(fig, snap, true);
            }
            window.Plotly.newPlot(el, fig.data || [], fig.layout, CONFIG);
            if (observer) { observer.observe(el); }
        } catch (err) {
            el.dataset.rendered = "error";
            el.innerHTML = '<p class="text-xs text-rose-400 p-4">Graphique indisponible.</p>';
            if (window.console) { console.error("ml_charts:", err); }
        }
    }

    function updateChartsTheme() {
        if (!window.Plotly) { return; }
        var isLight = isLightMode();
        document.querySelectorAll('[data-plotly][data-rendered="1"]').forEach(function (el) {
            try {
                var snap = el._darkSnapshot || snapshotDark({ data: el.data, layout: el.layout });
                var fig = { data: el.data || [], layout: el.layout || {} };
                applyLightToFig(fig, snap, isLight);
                window.Plotly.redraw(el);
            } catch (err) {}
        });
    }

    window.addEventListener("theme-changed", updateChartsTheme);

    function slug(text) {
        return String(text || "figure")
            .toLowerCase()
            .replace(/[^a-z0-9]+/g, "-")
            .replace(/^-+|-+$/g, "")
            .slice(0, 60) || "figure";
    }

    function wait(ms) {
        return new Promise(function (resolve) { setTimeout(resolve, ms); });
    }

    /*
     * Export every visible figure as a PNG, one after the other.  Browsers
     * throttle simultaneous downloads, hence the small delay between files.
     * The toolbar camera button keeps working for a single chart.
     */
    function downloadAll(root) {
        if (!window.Plotly || !window.Plotly.downloadImage) { return Promise.resolve(0); }
        var scope = root && root.querySelectorAll ? root : document;
        var charts = Array.prototype.filter.call(
            scope.querySelectorAll('[data-plotly][data-rendered="1"]'),
            isVisible
        );
        var chain = Promise.resolve();
        charts.forEach(function (el, index) {
            chain = chain.then(function () {
                var title = el.dataset.chartTitle || el.getAttribute("aria-label") || ("figure-" + (index + 1));
                return window.Plotly.downloadImage(el, {
                    format: "png",
                    scale: 2,
                    width: el.clientWidth || 1200,
                    height: el.clientHeight || 600,
                    filename: "ml-studio-" + slug(title)
                }).catch(function (err) {
                    if (window.console) { console.error("ml_charts: export", err); }
                });
            }).then(function () { return wait(350); });
        });
        return chain.then(function () { return charts.length; });
    }

    function render(root) {
        var scope = root && root.querySelectorAll ? root : document;
        scope.querySelectorAll("[data-plotly]:not([data-rendered])").forEach(function (el) {
            if (isVisible(el)) { renderOne(el); }
        });
        // Charts that were already drawn while hidden need a resize once shown.
        scope.querySelectorAll('[data-plotly][data-rendered="1"]').forEach(function (el) {
            if (isVisible(el) && window.Plotly) { window.Plotly.Plots.resize(el); }
        });
    }

    function purge(root) {
        if (!root || !root.querySelectorAll || !window.Plotly) { return; }
        root.querySelectorAll('[data-plotly][data-rendered="1"]').forEach(function (el) {
            if (observer) { observer.unobserve(el); }
            try { window.Plotly.purge(el); } catch (err) { /* already gone */ }
        });
    }

    document.addEventListener("DOMContentLoaded", function () { render(document); });
    document.addEventListener("htmx:afterSettle", function (event) { render(event.target); });
    document.addEventListener("htmx:beforeSwap", function (event) {
        if (event.detail && event.detail.target) { purge(event.detail.target); }
    });

    // Called by Alpine tab switches: x-show changes visibility without a swap.
    window.mlCharts = {
        render: function (root) { window.requestAnimationFrame(function () { render(root || document); }); },
        downloadAll: downloadAll
    };
})();
