"""
HuniAI — SPK Fuzzy Tsukamoto
Layout bersih, mudah dibaca, ramah pengguna.
"""
import copy
import altair as alt
import pandas as pd
import streamlit as st

from fuzzy_core import (
    PRESETS, Variabel, buat_rulesotomatis, kategori_dinami tsukamoto,
)

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="HuniAI · Kelayakan Hunian",
    page_icon="🏠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS minimal — hanya untuk yang tidak bisa dilakukan native Streamlit ──────
st.markdown("""
<style>
/* Sembunyikan elemen bawaan Streamlit yang tidak perlu */
#MainMenu { visibility: hidden; }
footer    { visibility: hidden; }

/* Hero banner */
.hero {
    background: linear-gradient(135deg, #1e3a5f 0%, #2563eb 100%);
    border-radius: 16px;
    padding: 2rem 2.4rem;
    color: #ffffff;
    margin-bottom: 2rem;
}
.hero h1 { font-size: 1.8rem; font-weight: 800; margin: 0 0 .4rem; }
.hero p  { font-size: 1rem; opacity: .85; margin: 0; }
.hero-row { display: flex; gap: 2.5rem; margin-top: 1.4rem; flex-wrap: wrap; }
.hero-stat .num { font-size: 2rem; font-weight: 900; line-height: 1; }
.hero-stat .lbl { font-size: .75rem; opacity: .7; text-transform: uppercase;
                  letter-spacing: .06em; margin-top: .15rem; }

/* Kartu hasil/skor */
.score-card {
    border-radius: 12px;
    padding: 1.2rem 1.5rem;
    color: #fff;
    margin: .5rem 0 1.2rem;
}
.score-card .obj  { font-size: .8rem; opacity: .8; margin-bottom: .2rem; }
.score-card .skor { font-size: 2.8rem; font-weight: 900; line-height: 1; }
.score-card .kat  { font-size: 1rem; font-weight: 700; margin-top: .3rem; }

/* Badge kategori */
.kat-badge {
    display: inline-block;
    padding: .25rem .8rem;
    border-radius: 999px;
    font-size: .8rem;
    font-weight: 700;
    color: #fff;
}

/* Panduan tabel */
.guide-tbl { width: 100%; border-collapse: collapse; font-size: .9rem; }
.guide-tbl th {
    background: #f1f5f9; color: #1e293b; font-weight: 700;
    padding: .6rem 1rem; text-align: left;
    border-bottom: 2px solid #e2e8f0;
}
.guide-tbl td { padding: .55rem 1rem; border-bottom: 1px solid #f1f5f9; color: #374151; }
.guide-tbl tr:hover td { background: #f8fafc; }
.guide-tbl code {
    background: #ede9fe; color: #5b21b6;
    padding: .1rem .4rem; border-radius: 4px;
}
</style>
""", unsafe_allow_html=True)

# ── Konstanta ─────────────────────────────────────────────────────────────────
WARNA = {
    "Sangat Layak": "#16a34a",
    "Layak":        "#2563eb",
    "Kurang Layak": "#d97706",
    "Tidak Layak":  "#dc2626",
}
EMOJI = {
    "Sangat Layak": "🟢",
    "Layak":        "🔵",
    "Kurang Layak": "🟡",
    "Tidak Layak":  "🔴",
}

TEMPLATE_KOSONG = {
    "judul": "Studi Kasus Kelayakan Hunian (Kustom)",
    "deskripsi": "Isi sendiri nama, kriteria, dan data hunian sesuai kebutuhan Anda.",
    "inputs": [
        Variabel("Jarak", "km", 0.0, 10.0, ("DEKAT", "JAUH"), "menurun"),
        Variabel("Harga Sewa", "juta/bln", 1.0, 10.0, ("MURAH", "MAHAL"), "menurun"),
        Variabel("Fasilitas", "skor 0–100", 0.0, 100.0, ("KURANG", "LENGKAP"), "menaik"),
    ],
    "output": Variabel("Kelayakan", "skor 0–100", 0.0, 100.0, ("RENDAH", "TINGGI"), "menaik"),
    "objek": [
        {"Kode": "OB1", "Nama Objek": "Hunian A", "Jarak": 2.0, "Harga Sewa": 3.0, "Fasilitas": 70.0},
        {"Kode": "OB2", "Nama Objek": "Hunian B", "Jarak": 5.0, "Harga Sewa": 2.0, "Fasilitas": 50.0},
    ],
}
SEMUA_TEMPLATE = {"✏️ Kustom (Isi Sendiri)": TEMPLATE_KOSONG, **PRESETS}


# ── Session state ─────────────────────────────────────────────────────────────
def muat_preset(nama: str):
    p = SEMUA_TEMPLATE[nama]
    ss = st.session_state
    ss.preset_aktif    = nama
    ss.judul           = p["judul"]
    ss.deskripsi       = p["deskripsi"]
    ss.inputs          = copy.deepcopy(p["inputs"])
    ss.output_var      = copy.deepcopy(p["output"])
    ss.min_baik        = len(p["inputs"]) // 2 + 1
    ss.rules           = buat_rules_otomatis(ss.inputs, ss.output_var, ss.min_baik)
    ss.objek_df        = pd.DataFrame(copy.deepcopy(p["objek"]))
    ss.batas           = {"sangat_layak": 75.0, "layak": 50.0, "kurang_layak": 25.0}


def init():
    if "inputs" not in st.session_state:
        muat_preset("Apartemen")


def bersihkan(df: pd.DataFrame, inputs: list) -> pd.DataFrame:
    df = df.copy()
    kolom = ["Kode", "Nama Objek"] + [v.nama for v in inputs]
    for col in kolom:
        if col not in df.columns:
            if   col == "Kode":       df[col] = [f"OB{i+1}" for i in range(len(df))]
            elif col == "Nama Objek": df[col] = [f"Hunian {i+1}" for i in range(len(df))]
            else:
                v = next(x for x in inputs if x.nama == col)
                df[col] = round((v.minimum + v.maksimum) / 2, 2)
    df = df[kolom].copy()
    for i in range(len(df)):
        if pd.isna(df.at[i, "Kode"])       or not str(df.at[i, "Kode"]).strip():       df.at[i, "Kode"]       = f"OB{i+1}"
        if pd.isna(df.at[i, "Nama Objek"]) or not str(df.at[i, "Nama Objek"]).strip(): df.at[i, "Nama Objek"] = f"Hunian {i+1}"
        for v in inputs:
            val = df.at[i, v.nama]
            df.at[i, v.nama] = round((v.minimum + v.maksimum) / 2, 2) if pd.isna(val) else float(val)
    return df.reset_index(drop=True)


def hitung_semua(df, inputs, out_var, rules, batas):
    rows = []
    for _, r in df.iterrows():
        nilai = [float(r[v.nama]) for v in inputs]
        z     = tsukamoto(inputs, out_var, rules, nilai)["z"]
        d     = {"Kode": str(r["Kode"]), "Nama Objek": str(r["Nama Objek"])}
        for v, val in zip(inputs, nilai):
            d[v.nama] = round(val, 2)
        d["Skor (z)"]  = round(z, 2)
        d["Kategori"]  = kategori_dinamis(z, batas)
        rows.append(d)
    if not rows:
        return pd.DataFrame(columns=["Rank", "Kode", "Nama Objek", "Skor (z)", "Kategori"])
    out = pd.DataFrame(rows).sort_values("Skor (z)", ascending=False).reset_index(drop=True)
    out.insert(0, "Rank", range(1, len(out) + 1))
    return out


# ── Chart helpers ─────────────────────────────────────────────────────────────
def _kurva_df(var: Variabel, n=201):
    xs = [var.minimum + i * (var.maksimum - var.minimum) / (n - 1) for i in range(n)]
    rows = []
    for x in xs:
        for h, mu in var.derajat(x).items():
            rows.append({"x": x, "μ": mu, "Himpunan": h})
    return pd.DataFrame(rows)


def chart_kurva_input(var: Variabel, x_val: float) -> alt.Chart:
    df  = _kurva_df(var)
    xc  = min(max(float(x_val), var.minimum), var.maksimum)
    pts = pd.DataFrame([{"x": xc, "μ": mu, "H": h} for h, mu in var.derajat(xc).items()])
    vl  = pd.DataFrame([{"x": xc}])
    cs  = alt.Scale(domain=list(var.himpunan), range=["#f97316", "#2563eb"])

    kurva = (
        alt.Chart(df).mark_line(strokeWidth=2.5)
        .encode(
            x=alt.X("x:Q", title=f"{var.nama} ({var.satuan})",
                    scale=alt.Scale(domain=[var.minimum, var.maksimum])),
            y=alt.Y("μ:Q", title="Derajat keanggotaan μ(x)",
                    scale=alt.Scale(domain=[0, 1.08])),
            color=alt.Color("Himpunan:N", scale=cs,
                            legend=alt.Legend(title=None, orient="bottom")),
            tooltip=["Himpunan:N",
                     alt.Tooltip("x:Q", format=".2f", title=var.nama),
                     alt.Tooltip("μ:Q", format=".3f", title="μ")],
        )
    )
    garis = (
        alt.Chart(vl).mark_rule(color="#dc2626", strokeWidth=2, strokeDash=[5, 4])
        .encode(x="x:Q")
    )
    titik = (
        alt.Chart(pts).mark_point(size=120, filled=True, stroke="#fff", strokeWidth=2)
        .encode(
            x="x:Q", y="μ:Q",
            color=alt.Color("H:N", scale=cs, legend=None),
            tooltip=["H:N",
                     alt.Tooltip("x:Q", format=".2f", title="x"),
                     alt.Tooltip("μ:Q", format=".3f", title="μ")],
        )
    )
    return (
        (kurva + garis + titik)
        .properties(
            height=260,
            title=alt.TitleParams(
                f"{var.nama}  —  nilai input = {x_val:g} {var.satuan}",
                fontSize=14, fontWeight="bold", anchor="start", color="#1e293b",
            ),
        )
        .configure_axis(labelFontSize=12, titleFontSize=12)
        .configure_legend(labelFontSize=12, titleFontSize=12)
    )


def chart_kurva_output(out_var: Variabel, z: float, batas: dict) -> alt.Chart:
    df  = _kurva_df(out_var)
    cs  = alt.Scale(domain=list(out_var.himpunan), range=["#dc2626", "#16a34a"])
    df_z = pd.DataFrame([{"x": z, "label": f"z = {z:.2f}"}])
    df_th = pd.DataFrame([
        {"x": batas["layak"],       "k": f"Layak (≥{batas['layak']:g})"},
        {"x": batas["sangat_layak"],"k": f"Sangat Layak (≥{batas['sangat_layak']:g})"},
    ])

    kurva  = (alt.Chart(df).mark_line(strokeWidth=2.5)
              .encode(x=alt.X("x:Q", title=f"{out_var.nama} ({out_var.satuan})",
                              scale=alt.Scale(domain=[out_var.minimum, out_var.maksimum])),
                      y=alt.Y("μ:Q", title="μ", scale=alt.Scale(domain=[0, 1.08])),
                      color=alt.Color("Himpunan:N", scale=cs,
                                      legend=alt.Legend(title=None, orient="bottom"))))
    skor   = (alt.Chart(df_z).mark_rule(color="#7c3aed", strokeWidth=2.5).encode(x="x:Q"))
    teks   = (alt.Chart(df_z).mark_text(align="left", dx=8, dy=-8, fontSize=14,
                                         fontWeight="bold", color="#7c3aed")
              .encode(x="x:Q", y=alt.value(16), text="label:N"))
    thresh = (alt.Chart(df_th).mark_rule(color="#94a3b8", strokeWidth=1.4, strokeDash=[4, 4])
              .encode(x="x:Q", tooltip=["k:N"]))

    return (
        (kurva + thresh + skor + teks)
        .properties(
            height=280,
            title=alt.TitleParams(
                "Posisi Skor Akhir pada Kurva Output",
                fontSize=14, fontWeight="bold", anchor="start", color="#1e293b",
            ),
        )
        .configure_axis(labelFontSize=12, titleFontSize=12)
        .configure_legend(labelFontSize=12)
    )


def chart_bar_skor(df_rank, out_var, batas) -> alt.Chart:
    domain_k = list(WARNA.keys())
    range_k  = list(WARNA.values())
    bars = (
        alt.Chart(df_rank)
        .mark_bar(cornerRadiusTopRight=6, cornerRadiusBottomRight=6)
        .encode(
            x=alt.X("Skor (z):Q",
                    scale=alt.Scale(domain=[out_var.minimum, out_var.maksimum]),
                    title=f"Skor Kelayakan (z)  |  maks = {out_var.maksimum:g}"),
            y=alt.Y("Nama Objek:N", sort="-x", title=None,
                    axis=alt.Axis(labelFontSize=13, labelFontWeight="bold")),
            color=alt.Color("Kategori:N",
                            scale=alt.Scale(domain=domain_k, range=range_k),
                            legend=alt.Legend(title="Kategori", orient="bottom",
                                              labelFontSize=12)),
            tooltip=["Rank:Q", "Kode:N", "Nama Objek:N",
                     "Skor (z):Q", "Kategori:N"],
        )
    )
    angka = (
        alt.Chart(df_rank)
        .mark_text(align="left", dx=6, fontSize=13, fontWeight="bold", color="#1e293b")
        .encode(x="Skor (z):Q",
                y=alt.Y("Nama Objek:N", sort="-x"),
                text=alt.Text("Skor (z):Q", format=".2f"))
    )
    df_ref = pd.DataFrame([
        {"x": batas["layak"],       "Batas": f"≥{batas['layak']:g} Layak"},
        {"x": batas["sangat_layak"],"Batas": f"≥{batas['sangat_layak']:g} Sangat Layak"},
    ])
    garis_ref = (
        alt.Chart(df_ref)
        .mark_rule(strokeDash=[5, 5], color="#94a3b8", strokeWidth=1.5)
        .encode(x="x:Q", tooltip=["Batas:N"])
    )
    return (
        (bars + angka + garis_ref)
        .properties(
            height=max(300, 55 * len(df_rank)),
            title=alt.TitleParams(
                "Peringkat Kelayakan Hunian",
                fontSize=15, fontWeight="bold", anchor="start", color="#1e293b",
            ),
        )
        .configure_axis(labelFontSize=12, titleFontSize=12)
        .configure_legend(labelFontSize=12)
    )


def chart_profil(df_rank, inputs) -> alt.Chart:
    rows = []
    for _, row in df_rank.iterrows():
        for v in inputs:
            n = v.naik(float(row[v.nama]))
            q = (1 - n) * 100 if v.arah_baik == "menurun" else n * 100
            rows.append({
                "Objek":        row["Nama Objek"],
                "Kriteria":     v.nama,
                "Kesesuaian %": round(q, 1),
                "Nilai asli":   f"{row[v.nama]} {v.satuan}",
            })
    df_n = pd.DataFrame(rows)
    return (
        alt.Chart(df_n)
        .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
        .encode(
            x=alt.X("Kriteria:N", title=None, axis=alt.Axis(labelAngle=-15, labelFontSize=12)),
            y=alt.Y("Kesesuaian %:Q", scale=alt.Scale(domain=[0, 100]),
                    title="Kesesuaian per kriteria  (100% = nilai terbaik)"),
            xOffset="Objek:N",
            color=alt.Color("Objek:N", legend=alt.Legend(title="Objek", orient="bottom",
                                                          labelFontSize=12)),
            tooltip=["Objek:N", "Kriteria:N", "Nilai asli:N", "Kesesuaian %:Q"],
        )
        .properties(
            height=320,
            title=alt.TitleParams(
                "Perbandingan Kualitas per Kriteria",
                fontSize=15, fontWeight="bold", anchor="start", color="#1e293b",
            ),
        )
        .configure_axis(labelFontSize=12, titleFontSize=12)
        .configure_legend(labelFontSize=12)
    )


def chart_alpha(df_rv, out_var) -> alt.Chart:
    col_maka = f"MAKA ({out_var.nama})"
    cs = alt.Scale(domain=list(out_var.himpunan), range=["#dc2626", "#16a34a"])
    return (
        alt.Chart(df_rv)
        .mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
        .encode(
            x=alt.X("Rule:N", sort=None, axis=alt.Axis(labelFontSize=11)),
            y=alt.Y("α-predikat:Q", scale=alt.Scale(domain=[0, 1]),
                    title="Kekuatan rule (α)"),
            color=alt.Color(f"{col_maka}:N", scale=cs,
                            legend=alt.Legend(title="Konsekuen", orient="bottom",
                                              labelFontSize=12)),
            tooltip=["Rule:N", "JIKA:N", "α-predikat:Q", "zᵢ:Q"],
        )
        .properties(
            height=260,
            title=alt.TitleParams("α-predikat tiap Rule",
                                   fontSize=14, fontWeight="bold", anchor="start", color="#1e293b"),
        )
        .configure_axis(labelFontSize=12, titleFontSize=12)
        .configure_legend(labelFontSize=12)
    )


def chart_zi(df_rv, out_var) -> alt.Chart:
    col_maka = f"MAKA ({out_var.nama})"
    cs = alt.Scale(domain=list(out_var.himpunan), range=["#dc2626", "#16a34a"])
    return (
        alt.Chart(df_rv)
        .mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5)
        .encode(
            x=alt.X("Rule:N", sort=None, axis=alt.Axis(labelFontSize=11)),
            y=alt.Y("zᵢ:Q",
                    scale=alt.Scale(domain=[out_var.minimum, out_var.maksimum]),
                    title="Nilai tegas zᵢ"),
            color=alt.Color(f"{col_maka}:N", scale=cs,
                            legend=alt.Legend(title="Konsekuen", orient="bottom",
                                              labelFontSize=12)),
            tooltip=["Rule:N", "α-predikat:Q", "zᵢ:Q", "αᵢ·zᵢ:Q"],
        )
        .properties(
            height=260,
            title=alt.TitleParams("Nilai tegas zᵢ tiap Rule",
                                   fontSize=14, fontWeight="bold", anchor="start", color="#1e293b"),
        )
        .configure_axis(labelFontSize=12, titleFontSize=12)
        .configure_legend(labelFontSize=12)
    )


# ── Init ──────────────────────────────────────────────────────────────────────
init()
ss          = st.session_state
ss.objek_df = bersihkan(ss.objek_df, ss.inputs)

inputs  = ss.inputs
out_var = ss.output_var
rules   = ss.rules
batas   = ss.batas


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("## 🏠 HuniAI")
    st.caption("Sistem Pendukung Keputusan · Fuzzy Tsukamoto")
    st.divider()

    st.markdown("### Template Studi Kasus")
    tmpl_keys = list(SEMUA_TEMPLATE.keys())
    cur_idx   = tmpl_keys.index(ss.preset_aktif) if ss.preset_aktif in tmpl_keys else 0
    tmpl_sel  = st.selectbox("Pilih template:", tmpl_keys, index=cur_idx, label_visibility="collapsed")
    if st.button("🔄 Muat Template Ini", use_container_width=True):
        muat_preset(tmpl_sel)
        st.rerun()

    st.divider()
    st.markdown("### Judul & Deskripsi")
    ss.judul     = st.text_input("Judul kasus", value=ss.judul)
    ss.deskripsi = st.text_area("Deskripsi singkat", value=ss.deskripsi, height=70)

    st.divider()
    st.markdown("### Ringkasan Model")
    c1, c2, c3 = st.columns(3)
    c1.metric("Kriteria", len(inputs))
    c2.metric("Rules",    len(rules))
    c3.metric("Objek",    len(ss.objek_df))

    st.divider()
    df_export = hitung_semua(ss.objek_df, inputs, out_var, rules, batas)
    st.download_button(
        "⬇️ Unduh Hasil (.csv)",
        data=df_export.to_csv(index=False).encode("utf-8"),
        file_name="hasil_hunia.csv",
        mime="text/csv",
        use_container_width=True,
    )


# ══════════════════════════════════════════════════════════════════════════════
# HERO
# ══════════════════════════════════════════════════════════════════════════════
df_rank  = hitung_semua(ss.objek_df, inputs, out_var, rules, batas)
top      = df_rank.iloc[0] if len(df_rank) > 0 else None
avg_z    = round(df_rank["Skor (z)"].mean(), 2) if len(df_rank) > 0 else 0
jml_lyk  = int(df_rank["Kategori"].isin(["Sangat Layak","Layak"]).sum()) if len(df_rank) > 0 else 0

n_obj   = len(ss.objek_df)
n_rules = len(rules)
top_name  = top["Nama Objek"] if top is not None else "-"
top_score = f"{top['Skor (z)']:.2f}" if top is not None else "-"

st.markdown(f"""
<div class="hero">
  <h1>🏠 {ss.judul}</h1>
  <p>{ss.deskripsi}</p>
  <div class="hero-row">
    <div class="hero-stat"><div class="num">{n_obj}</div><div class="lbl">Objek Hunian</div></div>
    <div class="hero-stat"><div class="num">{len(inputs)}</div><div class="lbl">Kriteria</div></div>
    <div class="hero-stat"><div class="num">{n_rules}</div><div class="lbl">Basis Aturan</div></div>
    <div class="hero-stat"><div class="num">{jml_lyk}/{len(df_rank) if df_rank is not None else 0}</div><div class="lbl">Lolos Kelayakan</div></div>
    <div class="hero-stat"><div class="num">#{top_name}</div><div class="lbl">Rekomendasi Terbaik</div></div>
  </div>
</div>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# TABS
# ══════════════════════════════════════════════════════════════════════════════
tab1, tab2, tab3, tab4 = st.tabs([
    "📋  Data & Peringkat",
    "🧮  Perhitungan Detail",
    "⚙️  Edit Kriteria & Aturan",
    "📘  Rumus & Panduan",
])


# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — DATA & PERINGKAT
# ══════════════════════════════════════════════════════════════════════════════
with tab1:

    # ── Tabel input objek ──────────────────────────────────────────────────
    st.subheader("📝 Daftar Objek Hunian")
    st.caption(
        "**Cara edit:** klik langsung pada sel untuk mengubah nama atau angka. "
        "Klik **+** di bawah tabel untuk menambah objek baru."
    )

    col_cfg = {
        "Kode":       st.column_config.TextColumn("Kode", width="small", required=True),
        "Nama Objek": st.column_config.TextColumn("Nama Objek", width="large", required=True),
    }
    for v in inputs:
        col_cfg[v.nama] = st.column_config.NumberColumn(
            f"{v.nama}  ({v.satuan})",
            min_value=float(v.minimum), max_value=float(v.maksimum), format="%.2f",
            help=f"Rentang: {v.minimum:g} – {v.maksimum:g} {v.satuan}.  "
                 f"Nilai terbaik: sisi «{v.himpunan_baik}»",
        )

    edited = st.data_editor(
        ss.objek_df, column_config=col_cfg,
        num_rows="dynamic", hide_index=True, use_container_width=True,
        key="ed_objek",
    )
    cleaned = bersihkan(edited, inputs)
    if not cleaned.equals(ss.objek_df):
        ss.objek_df = cleaned
        st.rerun()

    if len(df_rank) == 0:
        st.warning("Belum ada objek. Tambahkan minimal 1 baris di tabel di atas.")
        st.stop()

    st.divider()

    # ── Kartu peringkat 1 ─────────────────────────────────────────────────
    if top is not None:
        warna_top = WARNA.get(top["Kategori"], "#2563eb")
        emoji_top = EMOJI.get(top["Kategori"], "⚪")
        st.markdown(f"""
<div class="score-card" style="background: linear-gradient(135deg, {warna_top}dd, {warna_top}99);">
  <div class="obj">🥇 Rekomendasi Terbaik</div>
  <div class="skor">{top['Skor (z)']:.2f} <span style="font-size:1rem;opacity:.8">/ {out_var.maksimum:g}</span></div>
  <div class="kat">{emoji_top}  {top['Nama Objek']}  —  {top['Kategori']}</div>
</div>
""", unsafe_allow_html=True)

    # ── Metrik ringkasan ───────────────────────────────────────────────────
    m1, m2, m3 = st.columns(3)
    m1.metric("Rata-rata Skor", f"{avg_z:.2f}", help="Rata-rata skor z seluruh objek")
    m2.metric("Lolos Layak / S.Layak", f"{jml_lyk} dari {len(df_rank)}",
              help=f"Ambang batas layak ≥ {batas['layak']:g}")
    m3.metric("Objek Dievaluasi", len(df_rank))

    st.divider()

    # ── Tabel peringkat ───────────────────────────────────────────────────
    st.subheader("🏆 Tabel Peringkat")
    st.dataframe(
        df_rank, hide_index=True, use_container_width=True,
        column_config={
            "Rank": st.column_config.NumberColumn("Rank", width="small"),
            "Skor (z)": st.column_config.ProgressColumn(
                f"Skor Kelayakan (z)",
                min_value=float(out_var.minimum),
                max_value=float(out_var.maksimum),
                format="%.2f",
            ),
        },
    )

    st.divider()

    # ── Grafik peringkat (penuh lebar) ────────────────────────────────────
    st.subheader("📊 Grafik Perbandingan Skor")
    st.altair_chart(chart_bar_skor(df_rank, out_var, batas), use_container_width=True)

    st.divider()

    # ── Grafik profil kriteria (penuh lebar) ──────────────────────────────
    st.subheader("🎯 Profil Kualitas per Kriteria")
    st.caption("Menunjukkan seberapa unggul tiap objek pada setiap kriteria (100% = nilai paling menguntungkan).")
    st.altair_chart(chart_profil(df_rank, inputs), use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — PERHITUNGAN DETAIL
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.subheader("🧮 Perhitungan Fuzzy Tsukamoto — Langkah demi Langkah")
    st.caption("Pilih objek dari daftar atau simulasikan nilai sendiri untuk melihat seluruh proses perhitungan.")

    sumber = st.radio("Sumber data:", ["Pilih dari daftar objek", "Simulasi manual (What-If)"], horizontal=True)

    nilai_uji, label_obj = [], "Simulasi"

    if sumber == "Pilih dari daftar objek" and len(ss.objek_df) > 0:
        nama_list = [f"{r['Kode']}  —  {r['Nama Objek']}" for _, r in ss.objek_df.iterrows()]
        pilihan   = st.selectbox("Pilih objek:", nama_list)
        idx_p     = nama_list.index(pilihan)
        row_p     = ss.objek_df.iloc[idx_p]
        label_obj = row_p["Nama Objek"]
        nilai_uji = [float(row_p[v.nama]) for v in inputs]

        # Tampilkan nilai input
        ci = st.columns(len(inputs))
        for c, v, val in zip(ci, inputs, nilai_uji):
            c.metric(v.nama, f"{val:g} {v.satuan}")
    else:
        st.caption("Geser slider → skor diperbarui otomatis.")
        sc = st.columns(min(3, max(1, len(inputs))))
        for i, v in enumerate(inputs):
            default = round((v.minimum + v.maksimum) / 2, 2)
            step    = max(round((v.maksimum - v.minimum) / 100, 4), 0.01)
            val = sc[i % len(sc)].slider(
                f"{v.nama}  ({v.satuan})",
                float(v.minimum), float(v.maksimum), float(default), float(step),
                key=f"sim_{v.nama}",
            )
            nilai_uji.append(float(val))

    # Hitung
    hasil      = tsukamoto(inputs, out_var, rules, nilai_uji)
    z_akhir    = hasil["z"]
    kat_akhir  = kategori_dinamis(z_akhir, batas)
    warna_k    = WARNA.get(kat_akhir, "#2563eb")
    emoji_k    = EMOJI.get(kat_akhir, "⚪")
    sum_alpha  = sum(h["alpha"] for h in hasil["rules"])
    sum_az     = sum(h["alpha"] * h["z"] for h in hasil["rules"])

    # Kartu hasil
    st.markdown(f"""
<div class="score-card" style="background: linear-gradient(135deg, {warna_k}dd, {warna_k}99);">
  <div class="obj">Hasil untuk: <b>{label_obj}</b></div>
  <div class="skor">{z_akhir:.2f} <span style="font-size:1rem;opacity:.8">/ {out_var.maksimum:g}</span></div>
  <div class="kat">{emoji_k}  {kat_akhir}</div>
</div>
""", unsafe_allow_html=True)

    st.divider()

    # ── LANGKAH 1: Fuzzifikasi ────────────────────────────────────────────
    st.subheader("Langkah 1 — Fuzzifikasi")
    st.markdown(
        "Setiap nilai input diubah menjadi **derajat keanggotaan (μ)** menggunakan "
        "fungsi keanggotaan linear.\n\n"
        "- **Kurva menurun**: μ = (maks − x) / (maks − min)\n"
        "- **Kurva menaik** : μ = (x − min) / (maks − min)"
    )

    baris_f = []
    for var, x_val, d in zip(inputs, nilai_uji, hasil["derajat"]):
        rentang = var.maksimum - var.minimum
        xc = min(max(x_val, var.minimum), var.maksimum)
        for idx_h, (himp, mu) in enumerate(d.items()):
            if idx_h == 0:
                rumus = f"({var.maksimum:g} − {xc:g}) / ({var.maksimum:g} − {var.minimum:g}) = {mu:.4f}"
            else:
                rumus = f"({xc:g} − {var.minimum:g}) / ({var.maksimum:g} − {var.minimum:g}) = {mu:.4f}"
            baris_f.append({
                "Variabel Input":   f"{var.nama}  (x = {x_val:g} {var.satuan})",
                "Himpunan":         himp,
                "Tipe Kurva":       "📉 Menurun" if idx_h == 0 else "📈 Menaik",
                "Rumus μ(x)":       rumus if rentang > 0 else "0.0000",
                "Derajat μ":        round(mu, 4),
            })
    st.dataframe(pd.DataFrame(baris_f), hide_index=True, use_container_width=True)

    # Grafik keanggotaan — satu per satu, penuh lebar
    st.markdown("#### Grafik Kurva Keanggotaan Input")
    for var, x_val in zip(inputs, nilai_uji):
        st.altair_chart(chart_kurva_input(var, x_val), use_container_width=True)

    st.divider()

    # ── LANGKAH 2 & 3: Evaluasi Rule ──────────────────────────────────────
    st.subheader("Langkah 2 & 3 — Evaluasi Rule & Inferensi")
    st.markdown(
        "**α-predikat** dihitung dengan mengambil nilai **MIN** dari seluruh derajat keanggotaan kondisi "
        "(Operator AND Zadeh). Lalu setiap rule menghasilkan nilai tegas **zᵢ** dari kurva output monoton."
    )

    hanya_aktif = st.checkbox("Tampilkan hanya rule yang aktif (α > 0)", value=False)

    col_maka = f"MAKA ({out_var.nama})"
    baris_r  = []
    for h in hasil["rules"]:
        if hanya_aktif and h["alpha"] <= 0:
            continue
        mu_list = [f"{d[k]:.3f}" for d, k in zip(hasil["derajat"], h["kondisi"])]
        baris_r.append({
            "Rule":          h["rule"],
            "JIKA":          " DAN ".join(h["kondisi"]),
            "μ tiap kondisi": f"min({', '.join(mu_list)})",
            "α-predikat":    round(h["alpha"], 4),
            col_maka:        h["konsekuen"],
            "zᵢ":            round(h["z"], 2),
            "αᵢ·zᵢ":         round(h["alpha"] * h["z"], 3),
        })
    df_rv = pd.DataFrame(baris_r)
    st.dataframe(df_rv, hide_index=True, use_container_width=True)

    if len(df_rv) > 0:
        st.markdown("#### Grafik Kekuatan Rule & Nilai Tegas zᵢ")
        # Dua grafik — masing-masing penuh lebar
        st.altair_chart(chart_alpha(df_rv, out_var), use_container_width=True)
        st.altair_chart(chart_zi(df_rv, out_var), use_container_width=True)

    st.divider()

    # ── LANGKAH 4: Defuzzifikasi ───────────────────────────────────────────
    st.subheader("Langkah 4 — Defuzzifikasi (Rata-rata Terbobot)")
    st.markdown(
        "Skor akhir dihitung sebagai **rata-rata terbobot** dari seluruh zᵢ dengan bobot α-predikat:"
    )
    st.latex(
        r"z = \frac{\sum \alpha_i \cdot z_i}{\sum \alpha_i}"
        rf" = \frac{{{sum_az:.4f}}}{{{sum_alpha:.4f}}} = {z_akhir:.2f}"
    )
    st.info(
        f"**Σ α = {sum_alpha:.4f}**  |  **Σ (α · z) = {sum_az:.4f}**  \n"
        f"→  Skor akhir **z = {z_akhir:.2f}**  →  Kategori: **{emoji_k} {kat_akhir}**"
    )

    st.markdown("#### Posisi Skor Akhir pada Kurva Output")
    st.altair_chart(chart_kurva_output(out_var, z_akhir, batas), use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — EDIT KRITERIA & ATURAN
# ══════════════════════════════════════════════════════════════════════════════
with tab3:

    # ── 3A: Kriteria Input ────────────────────────────────────────────────
    st.subheader("📐 Edit Kriteria / Variabel Input")
    st.caption(
        "Ubah nama, satuan, rentang min–maks, label himpunan, dan sisi menguntungkan. "
        "Tambah baris ➕ untuk menambah kriteria baru. Tekan **Terapkan** setelah selesai."
    )

    with st.expander("ℹ️ Panduan kolom", expanded=False):
        st.markdown("""
| Kolom | Penjelasan |
|---|---|
| **Nama Kriteria** | Nama variabel, misal: Jarak, Harga Sewa, Fasilitas |
| **Satuan** | Satuan nilai, misal: km, juta/bln, skor 0–100 |
| **Min / Maks** | Batas bawah dan atas nilai yang mungkin |
| **Label Menurun** | Nama himpunan untuk nilai *kecil* (misal: DEKAT, MURAH) |
| **Label Menaik** | Nama himpunan untuk nilai *besar* (misal: JAUH, MAHAL) |
| **Sisi Menguntungkan** | `menurun` = nilai kecil lebih baik · `menaik` = nilai besar lebih baik |
""")

    df_krit = pd.DataFrame([{
        "Nama Kriteria":        v.nama,
        "Satuan":               v.satuan,
        "Min":                  float(v.minimum),
        "Maks":                 float(v.maksimum),
        "Label Menurun":        v.himpunan[0],
        "Label Menaik":         v.himpunan[1],
        "Sisi Menguntungkan":   v.arah_baik,
    } for v in inputs])

    edited_krit = st.data_editor(
        df_krit, num_rows="dynamic", hide_index=True, use_container_width=True,
        key="ed_krit",
        column_config={
            "Nama Kriteria":        st.column_config.TextColumn("Nama Kriteria", required=True),
            "Satuan":               st.column_config.TextColumn("Satuan", required=True),
            "Min":                  st.column_config.NumberColumn("Min", format="%.2f", required=True),
            "Maks":                 st.column_config.NumberColumn("Maks", format="%.2f", required=True),
            "Label Menurun":        st.column_config.TextColumn("Label Menurun", required=True,
                                        help="Contoh: DEKAT, MURAH, KECIL — nilai kecil = sisi ini"),
            "Label Menaik":         st.column_config.TextColumn("Label Menaik", required=True,
                                        help="Contoh: JAUH, MAHAL, BESAR — nilai besar = sisi ini"),
            "Sisi Menguntungkan":   st.column_config.SelectboxColumn(
                "Sisi Menguntungkan", options=["menurun", "menaik"], required=True,
                help="'menurun' = nilai kecil lebih baik (Harga MURAH, Jarak DEKAT). "
                     "'menaik' = nilai besar lebih baik (Fasilitas LENGKAP, Luas BESAR)."),
        },
    )

    if len(edited_krit) > 5:
        st.warning(f"⚠️ {len(edited_krit)} kriteria menghasilkan {2**len(edited_krit)} rule — disarankan 2–5 kriteria.")

    if st.button("💾 Terapkan Perubahan Kriteria", type="primary"):
        valid, new_inputs, seen = True, [], set()
        if len(edited_krit) == 0:
            st.error("Minimal harus ada 1 kriteria.")
            valid = False
        for idx, row in edited_krit.iterrows():
            nama = str(row["Nama Kriteria"]).strip() if not pd.isna(row["Nama Kriteria"]) else f"K{idx+1}"
            sat  = str(row["Satuan"]).strip()        if not pd.isna(row["Satuan"]) else "skor"
            mn   = 0.0   if pd.isna(row["Min"])  else float(row["Min"])
            mx   = 100.0 if pd.isna(row["Maks"]) else float(row["Maks"])
            h0   = str(row["Label Menurun"]).strip().upper() if not pd.isna(row["Label Menurun"]) else "RENDAH"
            h1   = str(row["Label Menaik"]).strip().upper()  if not pd.isna(row["Label Menaik"])  else "TINGGI"
            arah = row["Sisi Menguntungkan"] if row["Sisi Menguntungkan"] in ("menurun","menaik") else "menurun"
            if not nama or nama in seen: st.error(f"Nama '{nama}' kosong atau duplikat."); valid=False; break
            if mx <= mn:                 st.error(f"'{nama}': Maks harus lebih besar dari Min."); valid=False; break
            if h0 == h1:                 st.error(f"'{nama}': Label Menurun dan Menaik tidak boleh sama."); valid=False; break
            seen.add(nama)
            new_inputs.append(Variabel(nama, sat, mn, mx, (h0, h1), arah))
        if valid:
            old_df    = ss.objek_df.copy()
            old_names = [v.nama for v in inputs]
            if len(new_inputs) == len(old_names):
                rmap = {o: n.nama for o, n in zip(old_names, new_inputs) if o != n.nama}
                old_df = old_df.rename(columns=rmap)
            ss.inputs     = new_inputs
            ss.objek_df   = bersihkan(old_df, new_inputs)
            ss.min_baik   = max(1, len(new_inputs) // 2 + 1)
            ss.rules      = buat_rules_otomatis(new_inputs, ss.output_var, ss.min_baik)
            st.success(f"✅ Berhasil! {len(new_inputs)} kriteria, {len(ss.rules)} rules dibuat otomatis.")
            st.rerun()

    st.divider()

    # ── 3B: Output & Kategori ─────────────────────────────────────────────
    st.subheader("🎯 Variabel Output & Ambang Batas Kategori")
    st.caption("Ubah nama, satuan, rentang variabel output dan ambang batas untuk tiap kategori kelayakan.")

    with st.form("form_output"):
        fc1, fc2 = st.columns(2)
        o_nama = fc1.text_input("Nama variabel output", value=out_var.nama)
        o_sat  = fc2.text_input("Satuan", value=out_var.satuan)

        fc3, fc4 = st.columns(2)
        o_min = fc3.number_input("Minimum output", value=float(out_var.minimum))
        o_max = fc4.number_input("Maksimum output", value=float(out_var.maksimum))

        fc5, fc6 = st.columns(2)
        o_h0 = fc5.text_input("Label himpunan menurun (nilai kecil)", value=out_var.himpunan[0])
        o_h1 = fc6.text_input("Label himpunan menaik  (nilai besar)", value=out_var.himpunan[1])

        st.markdown("**Ambang batas kategori kelayakan:**")
        fc7, fc8, fc9 = st.columns(3)
        th_sl = fc7.number_input(f"🟢 Sangat Layak  (z ≥ ...)", value=float(batas["sangat_layak"]))
        th_l  = fc8.number_input(f"🔵 Layak         (z ≥ ...)", value=float(batas["layak"]))
        th_kl = fc9.number_input(f"🟡 Kurang Layak  (z ≥ ...)", value=float(batas["kurang_layak"]))
        st.caption(f"🔴 Tidak Layak = z < {th_kl:g}")

        if st.form_submit_button("💾 Simpan Pengaturan Output & Kategori", use_container_width=True):
            if o_max <= o_min:
                st.error("Maksimum harus lebih besar dari Minimum.")
            elif o_h0.strip().upper() == o_h1.strip().upper():
                st.error("Label himpunan tidak boleh sama.")
            elif not (th_sl > th_l > th_kl):
                st.error("Urutan harus: Sangat Layak > Layak > Kurang Layak.")
            else:
                old_h0, old_h1 = out_var.himpunan
                nh0, nh1       = o_h0.strip().upper(), o_h1.strip().upper()
                ss.output_var  = Variabel(o_nama.strip(), o_sat.strip(),
                                          float(o_min), float(o_max), (nh0, nh1), "menaik")
                ss.rules       = [(kond, nh1 if kons == old_h1 else nh0) for kond, kons in ss.rules]
                ss.batas       = {"sangat_layak": float(th_sl), "layak": float(th_l), "kurang_layak": float(th_kl)}
                st.success("✅ Pengaturan output & kategori disimpan!")
                st.rerun()

    st.divider()

    # ── 3C: Basis Aturan ──────────────────────────────────────────────────
    st.subheader(f"📜 Basis Aturan Fuzzy  ({len(rules)} rules)")
    st.caption(
        "Kolom **MAKA** bisa diubah manual untuk tiap rule. "
        "Gunakan tombol **Generate Ulang** untuk membuat aturan otomatis."
    )

    gb1, gb2 = st.columns([2, 1])
    mb_ui = gb1.slider(
        f"Minimal kondisi baik agar hasil → {out_var.himpunan[1]} (Menaik)",
        1, max(1, len(inputs)),
        value=min(ss.get("min_baik", len(inputs) // 2 + 1), max(1, len(inputs))),
        help="Misal nilai 2: jika ≥2 dari 3 kondisi berada di sisi menguntungkan → output TINGGI/BAIK."
    )
    if gb2.button("⚡ Generate Ulang Rules", use_container_width=True):
        ss.min_baik = mb_ui
        ss.rules    = buat_rules_otomatis(inputs, out_var, mb_ui)
        st.rerun()

    df_re = pd.DataFrame([
        {"Rule": f"R{i}", "JIKA": " DAN ".join(k), "MAKA": c}
        for i, (k, c) in enumerate(rules, 1)
    ])
    edited_re = st.data_editor(
        df_re, hide_index=True, use_container_width=True,
        height=min(400, 40 + 36 * len(rules)),
        disabled=["Rule", "JIKA"], key="ed_rules",
        column_config={
            "Rule": st.column_config.TextColumn("Rule", width="small"),
            "JIKA": st.column_config.TextColumn("JIKA (Kondisi)"),
            "MAKA": st.column_config.SelectboxColumn(
                f"MAKA — {out_var.nama}",
                options=list(out_var.himpunan), required=True,
            ),
        },
    )
    new_rules = [(rules[i][0], edited_re.iloc[i]["MAKA"]) for i in range(len(rules))]
    if new_rules != ss.rules:
        ss.rules = new_rules
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — RUMUS & PANDUAN
# ══════════════════════════════════════════════════════════════════════════════
with tab4:

    col_r, col_p = st.columns([1.1, 1])

    # ── Rumus ─────────────────────────────────────────────────────────────
    with col_r:
        st.subheader("📐 Rumus Metode Fuzzy Tsukamoto")
        h0, h1 = out_var.himpunan

        st.markdown("#### 1. Fuzzifikasi — Fungsi Keanggotaan Linear")
        st.markdown(f"Kurva **Menaik** (himpunan `{h1}`):")
        st.latex(r"\mu_{menaik}(x) = \frac{x - \min}{\max - \min}")
        st.markdown(f"Kurva **Menurun** (himpunan `{h0}`):")
        st.latex(r"\mu_{menurun}(x) = 1 - \mu_{menaik}(x) = \frac{\max - x}{\max - \min}")

        st.markdown("#### 2. Evaluasi Rule — Operator AND Zadeh (Minimum)")
        st.latex(r"\alpha_i = \min\!\left(\mu_{1},\; \mu_{2},\; \dots,\; \mu_{n}\right)")

        st.markdown("#### 3. Inferensi — Nilai Tegas zᵢ (Kurva Monoton)")
        st.markdown(f"Jika konsekuen **Menaik** (`{h1}`):")
        st.latex(r"z_i = \min_{out} + \alpha_i \cdot (\max_{out} - \min_{out})")
        st.markdown(f"Jika konsekuen **Menurun** (`{h0}`):")
        st.latex(r"z_i = \max_{out} - \alpha_i \cdot (\max_{out} - \min_{out})")

        st.markdown("#### 4. Defuzzifikasi — Rata-rata Terbobot")
        st.latex(r"z = \frac{\displaystyle\sum_{i=1}^{R} \alpha_i \cdot z_i}{\displaystyle\sum_{i=1}^{R} \alpha_i}")

    # ── Variabel aktif ────────────────────────────────────────────────────
    with col_p:
        st.subheader("📋 Variabel & Himpunan yang Aktif")
        st.dataframe(pd.DataFrame([{
            "Variabel":     v.nama,
            "Tipe":         "Input" if v in inputs else "Output",
            "Rentang":      f"{v.minimum:g} – {v.maksimum:g} {v.satuan}",
            "Himpunan ↓":   v.himpunan[0],
            "Himpunan ↑":   v.himpunan[1],
            "Sisi Baik":    v.himpunan_baik if v in inputs else out_var.himpunan[1],
        } for v in inputs + [out_var]]), hide_index=True, use_container_width=True)

        st.markdown(" ")
        st.subheader(f"📋 Basis Aturan Aktif  ({len(rules)} rules)")
        st.dataframe(pd.DataFrame([{
            "Rule": f"R{i}",
            "JIKA": " DAN ".join(f"{v.nama} = {k}" for v, k in zip(inputs, kond)),
            f"MAKA {out_var.nama}": kons,
        } for i, (kond, kons) in enumerate(rules, 1)]), hide_index=True, use_container_width=True)

    st.divider()

    # ── Panduan ───────────────────────────────────────────────────────────
    st.subheader("📖 Panduan Penggunaan")
    st.markdown("""
<table class="guide-tbl">
<tr><th>Saya ingin…</th><th>Caranya</th></tr>
<tr><td>Ganti nama objek (Apt A, Kost B, Villa C…)</td>
    <td>Tab <b>Data & Peringkat</b> → klik kolom <code>Nama Objek</code></td></tr>
<tr><td>Ubah nilai kriteria per objek</td>
    <td>Tab <b>Data & Peringkat</b> → klik sel angka</td></tr>
<tr><td>Tambah objek baru</td>
    <td>Tab <b>Data & Peringkat</b> → klik <b>+</b> di bawah tabel</td></tr>
<tr><td>Hapus objek</td>
    <td>Tab <b>Data & Peringkat</b> → centang baris → tekan Delete</td></tr>
<tr><td>Lihat semua perhitungan langkah demi langkah</td>
    <td>Tab <b>Perhitungan Detail</b> → pilih objek</td></tr>
<tr><td>Coba simulasi nilai berbeda (What-If)</td>
    <td>Tab <b>Perhitungan Detail</b> → pilih <b>Simulasi manual</b></td></tr>
<tr><td>Tambah kriteria baru (misal: Keamanan, Luas)</td>
    <td>Tab <b>Edit Kriteria</b> → klik <b>+</b> di tabel kriteria → <b>Terapkan</b></td></tr>
<tr><td>Ubah label himpunan (DEKAT/JAUH, MURAH/MAHAL…)</td>
    <td>Tab <b>Edit Kriteria</b> → kolom <code>Label Menurun</code> / <code>Label Menaik</code></td></tr>
<tr><td>Ubah ambang batas (Layak ≥ 50 → 60)</td>
    <td>Tab <b>Edit Kriteria</b> → bagian <b>Output & Kategori</b></td></tr>
<tr><td>Edit rule fuzzy secara manual</td>
    <td>Tab <b>Edit Kriteria</b> → kolom <code>MAKA</code> di tabel rules</td></tr>
<tr><td>Ganti template (Kos / Apartemen / Rumah)</td>
    <td>Sidebar kiri → <b>Template Studi Kasus</b> → <b>Muat Template</b></td></tr>
<tr><td>Mulai studi kasus dari nol</td>
    <td>Sidebar kiri → pilih <code>✏️ Kustom (Isi Sendiri)</code></td></tr>
<tr><td>Unduh hasil ke file CSV / Excel</td>
    <td>Sidebar kiri → <b>Unduh Hasil (.csv)</b></td></tr>
</table>
""", unsafe_allow_html=True)
