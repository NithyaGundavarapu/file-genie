"""CSS theme for the file-genie Streamlit app: dark, high-contrast, teal/amber accents."""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Manrope:wght@400;500;600;700&display=swap');

*, *::before, *::after { font-family: 'Manrope', sans-serif !important; box-sizing: border-box; }
h1, h2, h3, .hero-title { font-family: 'Space Grotesk', sans-serif !important; }

.stApp {
    background: #0b1220;
    background-image:
        radial-gradient(ellipse at 10% 20%, rgba(20,184,166,0.16) 0%, transparent 45%),
        radial-gradient(ellipse at 90% 80%, rgba(245,158,11,0.12) 0%, transparent 45%);
    min-height: 100vh;
}

.stApp p, .stApp span, .stApp li, .stApp div { color: #e5e7eb; }
.stMarkdown p, .stMarkdown li { color: #e5e7eb !important; }

[data-testid="stSidebar"] {
    background: rgba(10,16,28,0.98) !important;
    border-right: 1px solid rgba(20,184,166,0.2) !important;
}
[data-testid="stSidebar"] h1, [data-testid="stSidebar"] h2, [data-testid="stSidebar"] h3,
[data-testid="stSidebar"] p, [data-testid="stSidebar"] span, [data-testid="stSidebar"] label,
[data-testid="stSidebar"] div { color: #ccd6e0 !important; }

.hero-wrap { text-align: center; padding: 2.2rem 1rem 0.5rem; }
.hero-badge {
    display: inline-block;
    background: rgba(20,184,166,0.14);
    border-radius: 50px;
    padding: 0.35rem 1.2rem;
    font-size: 0.72rem;
    font-weight: 700;
    color: #5eead4;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    margin-bottom: 1.1rem;
}
.hero-title {
    font-size: 3.2rem;
    font-weight: 700;
    line-height: 1.1;
    background: linear-gradient(135deg, #5eead4 0%, #38bdf8 55%, #fbbf24 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin-bottom: 0.6rem;
}
.hero-sub { font-size: 1rem; color: #94a3b8; margin-bottom: 0.4rem; }

.stTextInput input, .stTextArea textarea {
    background: rgba(255,255,255,0.04) !important;
    border: 1.5px solid rgba(20,184,166,0.35) !important;
    border-radius: 12px !important;
    color: #e5e7eb !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: #2dd4bf !important;
    box-shadow: 0 0 0 3px rgba(45,212,191,0.18) !important;
}

.stButton > button {
    background: linear-gradient(135deg, #0d9488, #0369a1) !important;
    color: white !important;
    border: none !important;
    border-radius: 12px !important;
    font-weight: 600 !important;
    padding: 0.5rem 1.4rem !important;
    box-shadow: 0 4px 16px rgba(13,148,136,0.35) !important;
    transition: transform 0.15s, box-shadow 0.15s !important;
}
.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 24px rgba(13,148,136,0.5) !important;
}

[data-testid="stFileUploaderDropzone"] {
    background: rgba(20,184,166,0.06) !important;
    border: 2px dashed rgba(94,234,212,0.4) !important;
    border-radius: 14px !important;
}

.result-card {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(20,184,166,0.25);
    border-radius: 16px;
    padding: 1.4rem 1.6rem;
    margin: 1rem 0;
}
.result-card .fname { font-size: 1.05rem; font-weight: 700; color: #e5e7eb; }
.result-card .fmeta { font-size: 0.8rem; color: #5eead4; margin-top: 0.2rem; }
.result-card .freason { font-size: 0.88rem; color: #94a3b8; margin-top: 0.6rem; line-height: 1.6; }

.file-pill {
    display: inline-flex; align-items: center; gap: 0.4rem;
    background: rgba(94,234,212,0.1);
    border-radius: 50px;
    padding: 0.3rem 0.9rem;
    font-size: 0.78rem; font-weight: 600; color: #5eead4;
    margin: 0.15rem 0.3rem 0.15rem 0;
}

[data-testid="stAlert"] {
    background: rgba(20,184,166,0.1) !important;
    border: none !important;
    border-left: 3px solid #2dd4bf !important;
    border-radius: 10px !important;
}
[data-testid="stAlert"] p { color: #ccfbf1 !important; }

hr { border: none; border-top: 1px solid rgba(20,184,166,0.18) !important; margin: 1rem 0; }
#MainMenu, footer, header { visibility: hidden; }
</style>
"""
