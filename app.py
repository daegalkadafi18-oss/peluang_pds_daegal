from dotenv import load_dotenv
load_dotenv()
import json
import os
import time
import urllib.error
import urllib.request
from math import comb
import numpy as np
from scipy import stats
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

# nama, diskrit, parameter (kunci, label, contoh), rumus, pembuat distribusi, syarat
D = {
 "binomial": ("Binomial", True, [("n","n",10),("p","p",0.5)], "P(X=k) = C(n,k) p^k (1-p)^(n-k)",
   lambda p: stats.binom(int(p["n"]), p["p"]), lambda p: p["n"]==int(p["n"]) and 0<p["n"]<=1000 and 0<p["p"]<1),
 "hipergeometrik": ("Hipergeometrik", True, [("N","Populasi N",50),("K","Sukses di populasi K",10),("n","Sampel n",8)], "P(X=k) = C(K,k) C(N-K,n-k) / C(N,n)",
   lambda p: stats.hypergeom(int(p["N"]), int(p["K"]), int(p["n"])), lambda p: all(p[i]==int(p[i]) for i in "NKn") and 0<=p["K"]<=p["N"]<=2000 and 0<p["n"]<=p["N"]),
 "geometrik": ("Geometrik (k mulai 1)", True, [("p","p",0.3)], "P(X=k) = (1-p)^(k-1) p",
   lambda p: stats.geom(p["p"]), lambda p: 0.001<=p["p"]<=1),
 "poisson": ("Poisson", True, [("lam","λ",4)], "P(X=k) = e^(-λ) λ^k / k!",
   lambda p: stats.poisson(p["lam"]), lambda p: 0<p["lam"]<=200),
 "normal": ("Normal", False, [("mu","μ",170),("sigma","σ",8)], "f(x) = 1/(σ√(2π)) e^(-(x-μ)²/(2σ²))",
   lambda p: stats.norm(p["mu"], p["sigma"]), lambda p: p["sigma"]>0),
 "uniform": ("Uniform", False, [("a","a",0),("b","b",10)], "f(x) = 1/(b-a)",
   lambda p: stats.uniform(p["a"], p["b"]-p["a"]), lambda p: p["b"]>p["a"]),
 "gamma": ("Gamma (β = skala)", False, [("alpha","α",3),("beta","β",2)], "f(x) = x^(α-1) e^(-x/β) / (β^α Γ(α))",
   lambda p: stats.gamma(p["alpha"], scale=p["beta"]), lambda p: p["alpha"]>0 and p["beta"]>0),
 "beta": ("Beta", False, [("alpha","α",2),("beta","β",5)], "f(x) = x^(α-1) (1-x)^(β-1) / B(α,β)",
   lambda p: stats.beta(p["alpha"], p["beta"]), lambda p: p["alpha"]>0 and p["beta"]>0),
}

def F(a, b): return f'<span class="f"><i>{a}</i><i>{b}</i></span>'

# rumus tampilan, keterangan, x contoh, x2 contoh
INFO = {
 "normal": ("f(x) = "+F("1","σ√(2π)")+" e<sup>−(x−μ)²/(2σ²)</sup>", "Data kontinu simetris.", 178, 186),
 "uniform": ("f(x) = "+F("1","b − a"), "Semua nilai antara a dan b sama mungkin.", 4, 7),
 "gamma": ("f(x) = "+F("x<sup>α−1</sup> e<sup>−x/β</sup>","β<sup>α</sup> Γ(α)"), "Waktu tunggu sampai α kejadian, β skala.", 8, 12),
 "beta": ("f(x) = "+F("x<sup>α−1</sup>(1−x)<sup>β−1</sup>","B(α,β)"), "Proporsi antara 0 dan 1.", 0.3, 0.6),
 "binomial": ("P(X=k) = C(n,k) p<sup>k</sup>(1−p)<sup>n−k</sup>", "Banyak sukses dari n percobaan.", 5, 7),
 "hipergeometrik": ("P(X=k) = "+F("C(K,k) C(N−K,n−k)","C(N,n)"), "Pengambilan tanpa pengembalian.", 2, 4),
 "geometrik": ("P(X=k) = (1−p)<sup>k−1</sup> p", "Percobaan ke berapa sukses pertama (k mulai 1).", 3, 5),
 "poisson": ("P(X=k) = "+F("e<sup>−λ</sup>λ<sup>k</sup>","k!"), "Banyak kejadian per selang.", 6, 8),
}

def term(key, p, k):
    v = {i: f"{n:g}" for i, n in p.items()}
    if key == "binomial":
        return f"C({v['n']},{k}) × {v['p']}<sup>{k}</sup> × {1-p['p']:.4g}<sup>{int(p['n'])-k}</sup>"
    if key == "hipergeometrik":
        N, K, n = (int(p[i]) for i in ("N", "K", "n"))
        return F(f"C({K},{k}) × C({N-K},{n-k})", f"C({N},{n})")
    if key == "geometrik":
        return f"{1-p['p']:.4g}<sup>{k-1}</sup> × {v['p']}"
    return F(f"e<sup>−{v['lam']}</sup> × {v['lam']}<sup>{k}</sup>", f"{k}!")

def baca(data):
    key = data["dist"]
    spec = D[key]
    p = {i: float(data["params"][i]) for i, _, _ in spec[2]}
    mode = data["mode"]
    x = float(data["x"])
    b = float(data["x2"]) if mode == "bt" else x
    if mode not in ("le", "ge", "bt", "eq") or (mode == "eq" and not spec[1]):
        raise ValueError
    if not all(np.isfinite([*p.values(), x, b])) or b < x or not spec[5](p):
        raise ValueError
    if spec[1]:
        if x != int(x) or b != int(b) or max(abs(x), abs(b)) > 1e6:
            raise ValueError
        x, b = int(x), int(b)
    return key, spec, p, mode, x, b, spec[4](p)

@app.errorhandler(ValueError)
@app.errorhandler(KeyError)
@app.errorhandler(TypeError)
def salah(_):
    return jsonify(error="Periksa isian: parameter harus valid, x bulat untuk diskrit, dan x₂ ≥ x."), 400

@app.get("/")
def index():
    menu = {k: dict(nama=v[0], diskrit=v[1], params=v[2], rumus=INFO[k][0], ket=INFO[k][1],
                    x=INFO[k][2], x2=INFO[k][3]) for k, v in D.items()}
    return render_template("index.html", menu=menu)

@app.post("/api/hitung")
def hitung():
    key, spec, p, mode, x, b, d = baca(request.get_json())
    mean, var = (float(v) for v in d.stats(moments="mv"))
    label = {"eq": f"P(X = {x})", "le": f"P(X ≤ {x})", "ge": f"P(X ≥ {x})", "bt": f"P({x} ≤ X ≤ {b})"}[mode]
    steps = ["Parameter: " + ", ".join(f"{lab} = {p[i]:g}" for i, lab, _ in spec[2]),
             f"E(X) = {mean:.6g}, varians = {var:.6g}, simpangan baku = {var**0.5:.6g}",
             "Rumus: " + INFO[key][0]]
    if spec[1]:
        lo, hi = (int(v) if np.isfinite(v) else None for v in d.support())
        hi = hi if hi is not None else int(d.ppf(1 - 1e-9))
        P = {"eq": d.pmf(x), "le": d.cdf(x), "ge": d.sf(x - 1), "bt": d.cdf(b) - d.cdf(x - 1)}[mode]
        i, j = {"eq": (x, x), "le": (lo, x), "ge": (lo, x - 1), "bt": (x, b)}[mode]
        i, j = max(i, lo), min(j, hi)
        if mode == "ge":
            steps.append(f"Komplemen: {label} = 1 − P(X ≤ {x-1})")
        steps += [f"P(X={k}) = {term(key, p, k)} = {d.pmf(k):.6f}" for k in range(i, min(j, i + 7) + 1)]
        if j - i > 7:
            steps.append(f"Suku k = {i+8} sampai {j} dihitung dengan cara yang sama.")
        steps.append(f"{label} = 1 − {d.cdf(x-1):.6f} = {P:.6f}" if mode == "ge" else f"Jumlah suku: {label} = {P:.6f}")
        a, z = int(d.ppf(1e-5)), int(d.ppf(1 - 1e-5))
        xs = np.arange(max(lo, a), min(z, max(lo, a) + 120) + 1)
        ys = d.pmf(xs)
    else:
        A, B = float(d.cdf(x)), float(d.cdf(b))
        P = {"le": A, "ge": 1 - A, "bt": B - A}[mode]
        if key == "normal":
            steps += [f"z = " + F(f"{v} − {p['mu']:g}", f"{p['sigma']:g}") + f" = {(v-p['mu'])/p['sigma']:.4f}" for v in sorted({x, b})]
        elif key == "uniform":
            steps.append("F(x) = " + F("x − a", "b − a") + ", dibatasi antara 0 dan 1")
        else:
            steps.append("F(x) adalah integral f(t) dari 0 sampai x, dihitung secara numerik.")
        steps.append(f"F({x}) = {A:.6f}" + (f", F({b}) = {B:.6f}" if mode == "bt" else ""))
        steps.append(f"{label} = " + {"le": f"F({x})", "ge": f"1 − F({x})", "bt": f"F({b}) − F({x})"}[mode] + f" = {P:.6f}")
        left, right = d.ppf(0.0005), d.ppf(0.9995)
        if key == "uniform":
            pad = (p["b"] - p["a"]) * 0.2
            left, right = p["a"] - pad, p["b"] + pad
        xs = np.linspace(left, right, 160)
        ys = d.pdf(xs)
    return jsonify(label=label, P=float(min(1, max(0, P))), mean=mean, steps=steps, diskrit=spec[1],
                   x=xs.tolist(), y=np.nan_to_num(ys, posinf=0).tolist(), cdf=d.cdf(xs).tolist())

@app.post("/api/simulasi")
def simulasi():
    *_, d = baca(request.get_json())
    return jsonify(sampel=d.rvs(size=5000).tolist())

# batas sederhana agar tagihan AI tidak membengkak: 20 permintaan per jam untuk seluruh situs
panggilan = []

class AIGagal(Exception):
    pass

@app.errorhandler(AIGagal)
def ai_gagal(e):
    return jsonify(error=str(e)), 503

def tanya_ai(prompt):
    kunci = os.getenv("GEMINI_API_KEY")
    if not kunci:
        raise AIGagal("GEMINI_API_KEY belum diatur di server.")
    panggilan[:] = [t for t in panggilan if time.time() - t < 3600]
    if len(panggilan) >= 20:
        raise AIGagal("Batas pemakaian AI tercapai. Coba lagi nanti.")
    panggilan.append(time.time())
    model = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    req = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode(),
        headers={"Content-Type": "application/json", "x-goog-api-key": kunci})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            data = json.load(r)
        parts = data["candidates"][0]["content"]["parts"]
        return "".join(i.get("text", "") for i in parts if not i.get("thought"))
    except urllib.error.HTTPError as e:
        app.logger.error("AI gagal %s: %s", e.code, e.read().decode(errors="replace"))
        pesan = {429: "Kuota gratis habis. Coba lagi nanti.", 503: "Server Gemini sedang sibuk. Coba lagi."}
        raise AIGagal(pesan.get(e.code, f"Layanan AI gagal (kode {e.code}). Lihat log server."))
    except Exception:
        app.logger.exception("AI gagal")
        raise AIGagal("Layanan AI gagal. Cek koneksi dan log server.")

@app.post("/api/ai")
def ai():
    riwayat = str(request.get_json()["riwayat"])[:4000]
    return jsonify(teks=tanya_ai("Tulis dalam bahasa Indonesia, teks biasa tanpa markdown: rangkum hasil berikut, "
        "buat satu soal studi kasus per distribusi dengan angka yang sama, lalu kunci jawaban.\n" + riwayat))

@app.post("/api/soal")
def soal():
    teks = str(request.get_json()["soal"])[:2000]
    daftar = {k: [i for i, _, _ in v[2]] for k, v in D.items()}
    jawab = tanya_ai('Ubah soal menjadi JSON saja: {"dist":..., "params":{...}, "mode":"le|ge|bt|eq", "x":..., "x2":..., "alasan":"singkat"}. '
        'Untuk diskrit, "lebih dari 6" berarti ge x=7, "kurang dari 6" berarti le x=5. eq hanya untuk diskrit. '
        f'Jika tidak cocok, dist null. Distribusi dan parameter: {daftar}\nSoal: {teks}')
    try:
        return jsonify(json.loads(jawab[jawab.index("{"):jawab.rindex("}") + 1]))
    except ValueError:
        raise AIGagal("Jawaban AI tidak terbaca. Coba tulis ulang soalnya.")

if __name__ == "__main__":
    app.run()
