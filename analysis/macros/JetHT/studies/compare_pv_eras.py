"""PV resolution (x, y, z) and pull width of several eras of one sample on one figure vs sqrt(sum pT^2), with a ratio
panel era / first era. Same layout as compare_eras.py: eras of several years get one panel column per year (same y
scales, ratios still to the first era). The pv_res jsons have no stat. errors and no fit status: no error bars, and
a value <= 0 (failed fit) is not drawn. Prints the median era / first era - 1 per quantity.
Usage (cmsenv): python3 compare_pv_eras.py <JetHT|ZeroBias> <outdir> <era1[:lumi]> <era2[:lumi]> ..."""
import sys, os, glob, json, numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, mplhep as hep

sample, outdir = sys.argv[1], sys.argv[2]
ERAS, LUMI = [], {}
for a in sys.argv[3:]:
    e, _, l = a.partition(":")
    ERAS.append(e); LUMI[e] = float(l) if l else None
REF = ERAS[0]
R = "/eos/home-k/kakang/IPres/analysis/{}/json/{}/pv_res"
XKEY = "pv_SumTrackPt2_sqrt"
QUANT = [("pvx", "PV resolution in x [$\\mu$m]"), ("pvy", "PV resolution in y [$\\mu$m]"),
         ("pvz", "PV resolution in z [$\\mu$m]"), ("pullx", "PV pull width in x"), ("pully", "PV pull width in y"),
         ("pullz", "PV pull width in z")]


def load(era):
    files = glob.glob(f"{R.format(sample, era)}/fit_*.json")
    d = {int(p.split("_")[-1].split(".")[0]): json.load(open(p)) for p in files}
    if not d:
        sys.exit(f"[ERROR] no pv_res jsons for {sample} {era}")
    o = sorted(d)
    x = np.array([d[i][XKEY] for i in o])
    y = {q: np.array([d[i][f"reso_data_{q}"] for i in o], dtype=float) for q, _ in QUANT}
    for q in y:
        y[q][y[q] <= 0] = np.nan
    return x, y


D = {e: load(e) for e in ERAS}
for e in ERAS[1:]:
    if len(D[e][0]) != len(D[REF][0]) or not np.allclose(D[e][0], D[REF][0]):
        sys.exit(f"[ERROR] {e} and {REF} have different PV binnings")
os.makedirs(outdir, exist_ok=True)
EVT = {"JetHT": "Multi-jet events", "ZeroBias": "Zero-bias events"}[sample]
COL = ["black", "tab:red", "tab:blue", "tab:green", "tab:orange", "tab:purple", "tab:brown"]
PANELS = [[e for e in ERAS if e[:4] == y] for y in sorted({e[:4] for e in ERAS})]
if max(len(p) for p in PANELS) > len(COL):
    sys.exit(f"[ERROR] more than {len(COL)} eras in one year, only {len(COL)} colors")
hep.style.use(hep.style.CMS)
x = D[REF][0]

for q, ylab in QUANT:
    n = len(PANELS)
    fig, axs = plt.subplots(2, n, figsize=(8.5 if n == 1 else 7 * n, 9), sharex=True, sharey="row", squeeze=False,
                            gridspec_kw={"height_ratios": [3, 1.2], "hspace": 0.05, "wspace": 0.05})
    y0 = D[REF][1][q]
    vals, rats = [], []
    for j, eras in enumerate(PANELS):
        ax, rx = axs[0, j], axs[1, j]
        for era, col in zip(eras, COL):
            y = D[era][1][q]
            lab = era + (f" ({LUMI[era]:g} fb$^{{-1}}$)" if LUMI[era] else "")
            ax.plot(x, y, "o", ms=4, color=col, label=lab)
            vals.append(y)
            if era != REF:
                rx.plot(x, y / y0, "o", ms=3, color=col)
                rats.append(y / y0)
        ax.legend(title=EVT, fontsize=13, title_fontsize=14, ncol=2, loc="upper right")
        rx.axhline(1, color="black", lw=1)
        rx.set_xlabel(r"$\sqrt{\sum p_T^2}$ [GeV]")
        if q.startswith("pull"):
            ax.axhline(1, color="gray", lw=1, ls="--")
    ax0, rx0 = axs[0, 0], axs[1, 0]
    v = np.concatenate(vals); v = v[np.isfinite(v)]
    if q.startswith("pull"):
        ax0.set_ylim(min(v.min(), 1) - 0.05, max(v.max(), 1) + 0.6 * (max(v.max(), 1) - min(v.min(), 1) + 0.1))
    else:
        ax0.set_ylim(0, v.max() * 1.4)
    ax0.set_ylabel(ylab, fontsize=20)
    hep.cms.label(label="Preliminary", data=True, ax=ax0, rlabel="(13.6 TeV)" if n == 1 else "")
    if n > 1:
        hep.cms.lumitext("(13.6 TeV)", ax=axs[0, -1])
    a = np.concatenate(rats); a = a[np.isfinite(a)]
    rx0.set_ylim(min(a.min(), 1) - 0.02, max(a.max(), 1) + 0.02)
    rx0.set_ylabel(f"era / {REF}", fontsize=20)
    fig.align_ylabels([ax0, rx0])
    fig.savefig(f"{outdir}/pv_{q}.png", dpi=100, bbox_inches="tight")
    plt.close(fig)
print("written to", outdir, len(os.listdir(outdir)), "files")

print(f"\nmedian era/{REF} - 1 [%] over the sqrt(sum pT^2) bins:")
print(f"{'':8s}" + "".join(f"{e:>8s}" for e in ERAS[1:]))
for q, _ in QUANT:
    y0 = D[REF][1][q]
    print(f"{q:8s}" + "".join(f"{np.nanmedian(D[e][1][q] / y0 - 1) * 100:+8.1f}" for e in ERAS[1:]))
