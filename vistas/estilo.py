"""Estilo visual del prototipo (pista roja, naranja de balón, tipografía Barlow)."""
import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Barlow+Condensed:wght@600;700;800&family=Barlow:wght@400;500;600;700&display=swap');
/* Solo el texto: los iconos de Streamlit usan su propia fuente y no deben heredarla */
html, body, .stApp, .stMarkdown p, .stMarkdown li, label, input, textarea { font-family: 'Barlow', system-ui, sans-serif; }
[data-testid="stIconMaterial"], .material-symbols-rounded { font-family: 'Material Symbols Rounded' !important; }
h1, h2, h3, [data-testid="stMetricValue"] { font-family: 'Barlow Condensed', 'Arial Narrow', sans-serif !important;
  text-transform: uppercase; letter-spacing: .01em; }
h1 { font-weight: 800 !important; color: #b3202a; }
[data-testid="stMetricValue"] { color: #c62828; font-weight: 700; }
[data-testid="stSidebar"] { background: #b3202a; }
[data-testid="stSidebar"] * { color: #ffffff; }
[data-testid="stSidebar"] [data-baseweb="select"] > div { background: #ffffff; border-color: rgba(255,255,255,.6); }
[data-testid="stSidebar"] [data-baseweb="select"] * { color: #0e1a2e !important; }
[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"] { background: #ffffff; }
[data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"] *,
[data-testid="stSidebar"] [data-testid="stSelectbox"] input { color: #0e1a2e !important; -webkit-text-fill-color: #0e1a2e !important; }
[data-testid="stSidebar"] button { background: rgba(255,255,255,.12); border-color: rgba(255,255,255,.3); }
.cargo { padding: 10px 12px; border-radius: 14px; background: rgba(255,255,255,.12); margin-bottom: 8px; }
.cargo .punto { display:inline-block; width:12px; height:12px; border-radius:50%; background:#ff6a1a; margin-right:6px; }
.cargo .punto.invitado { background:#b9cbef; }
.tarjeta { background:#fff; border:1px solid #dce3ed; border-radius:16px; padding:14px 16px; margin-bottom:10px; }
.tarjeta.activa { border-color:#c62828; box-shadow:0 4px 14px rgba(14,26,46,.08); }
.tarjeta .cat { font-family:'Barlow Condensed',sans-serif; font-weight:800; font-size:28px; text-transform:uppercase; line-height:1; }
.tarjeta .sub { color:#5a6a80; font-size:13px; }
.tarjeta .nums { display:flex; gap:18px; margin-top:10px; }
.tarjeta .nums b { display:block; font-family:'Barlow Condensed',sans-serif; font-size:24px; color:#c62828; line-height:1; }
.tarjeta .nums span { font-size:12px; color:#5a6a80; }
.tarjeta .dorsal { font-family:'Barlow Condensed',sans-serif; font-weight:800; font-size:40px; color:#ff6a1a; line-height:.9; }
.pill { display:inline-block; font-size:12px; font-weight:600; padding:2px 9px; border-radius:999px; }
.p-ok { background:#e1f4e8; color:#1f8f4e; } .p-warn { background:#fdf0d6; color:#b97600; } .p-bad { background:#fbe3e3; color:#cc3b3b; }
.acceso-cabecera { background:#b3202a; color:#fff; border-radius:20px; padding:26px 22px; margin-bottom:16px; }
.acceso-cabecera h1 { color:#fff; margin:12px 0 4px; font-size:34px; }
.acceso-cabecera p { color:#b9cbef; margin:0; }
.acceso-cabecera .logo { display:inline-grid; place-items:center; width:54px; height:54px; border-radius:16px;
  background:#ff6a1a; font-size:30px; }
</style>
"""


def aplicar_estilo() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def pill_disponibilidad(valor: str) -> str:
    clase = {"disponible": "p-ok", "sancionado": "p-warn"}.get(valor, "p-bad")
    return f'<span class="pill {clase}">{valor.capitalize()}</span>'
