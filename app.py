import streamlit as st
import json
import base64
import os
import re
from PIL import Image, ImageOps
import numpy as np
import io
from streamlit_drawable_canvas import st_canvas
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

# ─── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Arabic Handwriting Checker",
    page_icon="✍️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Load letter data ────────────────────────────────────────────────────────
@st.cache_data
def load_letters():
    path = os.path.join(os.path.dirname(__file__), "arabic_data", "letters_reference.json")
    with open(path, encoding="utf-8") as f:
        letters = json.load(f)
    return {l["letter"]: l for l in letters}, [l["letter"] for l in letters]

LETTERS_MAP, LETTERS_LIST = load_letters()

# ─── Styling ─────────────────────────────────────────────────────────────────
AMIRI_FONT_URL = "https://fonts.googleapis.com/css2?family=Amiri:ital,wght@0,400;0,700;1,400&family=Noto+Naskh+Arabic:wght@400;700&family=Inter:wght@300;400;600&display=swap"

st.markdown(f"""
<link href="{AMIRI_FONT_URL}" rel="stylesheet">
<style>
  /* ── Global ── */
  :root {{
    --gold:      #FF8F00;
    --gold-dark: #E65100;
    --gold-light:#FFD54F;
    --bg:        #1A1208;
    --surface:   #261A08;
    --surface2:  #332208;
    --text:      #FFF8E7;
    --text-muted:#C8A96E;
    --success:   #4CAF50;
    --warn:      #FF9800;
    --error:     #F44336;
  }}

  html, body, [data-testid="stAppViewContainer"] {{
    background: var(--bg);
    color: var(--text);
    font-family: 'Inter', sans-serif;
  }}

  /* header */
  .app-header {{
    text-align: center;
    padding: 2rem 1rem 1rem;
    background: linear-gradient(135deg, var(--surface) 0%, var(--bg) 100%);
    border-bottom: 2px solid var(--gold);
    margin-bottom: 1.5rem;
  }}
  .app-header h1 {{
    font-family: 'Amiri', serif;
    font-size: 3rem;
    color: var(--gold);
    margin: 0;
    text-shadow: 0 2px 12px rgba(255,143,0,.4);
  }}
  .app-header .arabic-subtitle {{
    font-family: 'Amiri', serif;
    font-size: 1.8rem;
    color: var(--gold-light);
    direction: rtl;
  }}
  .app-header p {{
    color: var(--text-muted);
    font-size: 1rem;
    margin: .4rem 0 0;
  }}

  /* cards */
  .card {{
    background: var(--surface);
    border: 1px solid rgba(255,143,0,.25);
    border-radius: 12px;
    padding: 1.4rem 1.6rem;
    margin-bottom: 1rem;
  }}
  .card-title {{
    font-size: .75rem;
    font-weight: 600;
    letter-spacing: .08em;
    text-transform: uppercase;
    color: var(--gold);
    margin-bottom: .8rem;
  }}

  /* big letter display */
  .letter-display {{
    font-family: 'Amiri', serif;
    font-size: 8rem;
    color: var(--gold);
    text-align: center;
    line-height: 1;
    direction: rtl;
    text-shadow: 0 4px 24px rgba(255,143,0,.35);
  }}
  .letter-display-small {{
    font-family: 'Amiri', serif;
    font-size: 5rem;
    color: var(--gold-light);
    text-align: center;
    direction: rtl;
    line-height: 1.1;
  }}

  /* score bar */
  .score-wrap {{ margin: .8rem 0; }}
  .score-label {{
    display: flex;
    justify-content: space-between;
    font-size: .85rem;
    color: var(--text-muted);
    margin-bottom: .3rem;
  }}
  .score-bar {{
    height: 10px;
    border-radius: 5px;
    background: var(--surface2);
    overflow: hidden;
  }}
  .score-fill {{
    height: 100%;
    border-radius: 5px;
    background: linear-gradient(90deg, var(--gold-dark), var(--gold));
    transition: width .6s ease;
  }}

  /* feedback badges */
  .badge {{
    display: inline-block;
    padding: .25rem .75rem;
    border-radius: 999px;
    font-size: .8rem;
    font-weight: 600;
    margin: .2rem;
  }}
  .badge-gold   {{ background: rgba(255,143,0,.2); color: var(--gold); border: 1px solid var(--gold); }}
  .badge-green  {{ background: rgba(76,175,80,.2); color: #81C784; border: 1px solid #4CAF50; }}
  .badge-red    {{ background: rgba(244,67,54,.2); color: #EF9A9A; border: 1px solid #F44336; }}

  /* arabic text */
  .arabic-text {{
    font-family: 'Amiri', serif;
    direction: rtl;
    text-align: right;
  }}
  .tip-box {{
    background: var(--surface2);
    border-left: 4px solid var(--gold);
    border-radius: 0 8px 8px 0;
    padding: .8rem 1rem;
    margin: .5rem 0;
    font-size: .9rem;
    color: var(--text-muted);
  }}

  /* letter grid */
  .letter-grid {{ display: flex; flex-wrap: wrap; gap: .5rem; justify-content: center; }}
  .letter-cell {{
    width: 52px; height: 52px;
    display: flex; align-items: center; justify-content: center;
    background: var(--surface);
    border: 1px solid rgba(255,143,0,.3);
    border-radius: 8px;
    font-family: 'Amiri', serif;
    font-size: 1.8rem;
    color: var(--gold-light);
    cursor: pointer;
    transition: all .2s;
    direction: rtl;
  }}
  .letter-cell:hover {{ background: var(--surface2); border-color: var(--gold); color: var(--gold); transform: scale(1.08); }}
  .letter-cell.selected {{ background: rgba(255,143,0,.2); border-color: var(--gold); color: var(--gold); }}

  /* sidebar */
  [data-testid="stSidebar"] {{
    background: var(--surface) !important;
    border-right: 1px solid rgba(255,143,0,.2);
  }}
  [data-testid="stSidebar"] .stRadio label,
  [data-testid="stSidebar"] .stSelectbox label,
  [data-testid="stSidebar"] label {{
    color: var(--text-muted) !important;
  }}

  /* buttons */
  .stButton > button {{
    background: linear-gradient(135deg, var(--gold-dark), var(--gold)) !important;
    color: #1A1208 !important;
    font-weight: 700 !important;
    border: none !important;
    border-radius: 8px !important;
    padding: .6rem 1.6rem !important;
    font-size: 1rem !important;
    transition: opacity .2s !important;
    width: 100%;
  }}
  .stButton > button:hover {{ opacity: .9 !important; }}

  /* dividers */
  hr {{ border-color: rgba(255,143,0,.15) !important; }}

  /* canvas wrapper border */
  .canvas-wrapper {{
    border: 2px dashed rgba(255,143,0,.4);
    border-radius: 12px;
    overflow: hidden;
    display: flex;
    justify-content: center;
    align-items: center;
    background: #0D0A04;
  }}

  /* forms display */
  .forms-grid {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: .5rem;
    text-align: center;
  }}
  .form-cell {{
    background: var(--surface2);
    border-radius: 8px;
    padding: .6rem .4rem;
  }}
  .form-cell .form-label {{ font-size: .65rem; color: var(--text-muted); margin-bottom: .3rem; }}
  .form-cell .form-letter {{
    font-family: 'Amiri', serif;
    font-size: 2rem;
    color: var(--gold-light);
    direction: rtl;
  }}

  /* hide streamlit chrome */
  #MainMenu, footer, header {{ visibility: hidden; }}
  [data-testid="stToolbar"] {{ display: none; }}
</style>
""", unsafe_allow_html=True)

# ─── Header ─────────────────────────────────────────────────────────────────
st.markdown("""
<div class="app-header">
  <div class="arabic-subtitle">مدرب الخط العربي</div>
  <h1>Arabic Handwriting Checker</h1>
  <p>Draw Arabic letters and get instant AI-powered calligraphy feedback</p>
</div>
""", unsafe_allow_html=True)

# ─── Session state ────────────────────────────────────────────────────────────
if "history" not in st.session_state:
    st.session_state.history = []
if "result" not in st.session_state:
    st.session_state.result = None
if "practice_letter" not in st.session_state:
    import random
    st.session_state.practice_letter = random.choice(LETTERS_LIST)
if "canvas_key" not in st.session_state:
    st.session_state.canvas_key = 0

# ─── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("### ✍️ Settings")
    mode = st.radio(
        "Mode",
        ["Free Draw", "Practice Mode"],
        index=0,
        help="Free Draw: write any letter. Practice: trace a shown letter.",
    )

    st.markdown("---")
    stroke_width = st.slider("Pen Width", 4, 20, 10)
    stroke_color = st.color_picker("Ink Color", "#FFFFFF")
    canvas_bg = "#1A1208"

    st.markdown("---")
    if mode == "Practice Mode":
        st.markdown("**Practice Letter**")
        options = [f"{l} — {LETTERS_MAP[l]['name_english']}" for l in LETTERS_LIST]
        selected_idx = st.selectbox(
            "Choose letter",
            range(len(LETTERS_LIST)),
            format_func=lambda i: options[i],
            index=LETTERS_LIST.index(st.session_state.practice_letter),
        )
        st.session_state.practice_letter = LETTERS_LIST[selected_idx]
        if st.button("🔀 Random Letter"):
            import random
            st.session_state.practice_letter = random.choice(LETTERS_LIST)
            st.session_state.canvas_key += 1
            st.session_state.result = None
            st.rerun()

    st.markdown("---")
    st.markdown("**Practice History**")
    if st.session_state.history:
        for entry in st.session_state.history[-8:][::-1]:
            score_color = "badge-green" if entry["score"] >= 70 else "badge-gold" if entry["score"] >= 40 else "badge-red"
            st.markdown(
                f'<span class="badge {score_color}">{entry["letter"]} {entry["name"]} — {entry["score"]}%</span>',
                unsafe_allow_html=True,
            )
    else:
        st.caption("No attempts yet. Start drawing!")

    st.markdown("---")
    if st.button("🗑️ Clear History"):
        st.session_state.history = []
        st.rerun()

# ─── Groq vision call ─────────────────────────────────────────────────────────
def analyze_drawing(image: Image.Image, target_letter: str | None = None) -> dict:
    """Send the canvas image to Groq vision and parse structured feedback."""
    client = Groq(api_key=os.environ.get("GROQ_API_KEY", ""))

    # Preprocess: white-on-black → white letter on white bg for better OCR
    img_rgb = image.convert("RGB")
    buf = io.BytesIO()
    img_rgb.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()

    letters_hint = "، ".join(f"{l} ({LETTERS_MAP[l]['name_english']})" for l in LETTERS_LIST)

    if target_letter:
        target_info = LETTERS_MAP[target_letter]
        practice_context = f"""
The student is practising the letter {target_letter} ({target_info['name_english']} / {target_info['name_arabic']}).
Description: {target_info['description']}
Common mistakes: {target_info['common_mistakes']}
"""
    else:
        practice_context = ""

    system_prompt = """You are an expert Arabic calligraphy teacher and handwriting analyst.
Your job is to analyse a student's handwritten Arabic letter drawn on a digital canvas
and provide structured, encouraging educational feedback.

Always respond in this EXACT JSON format (no markdown, no extra text):
{
  "detected_letter": "<single Arabic letter or 'unclear'>",
  "letter_name_english": "<English name>",
  "letter_name_arabic": "<Arabic name>",
  "confidence": <integer 0-100>,
  "accuracy_score": <integer 0-100>,
  "overall_feedback": "<2-3 encouraging sentences in English>",
  "strengths": ["<strength 1>", "<strength 2>"],
  "improvements": ["<improvement 1>", "<improvement 2>"],
  "specific_tips": ["<actionable tip 1>", "<actionable tip 2>", "<actionable tip 3>"],
  "encouragement": "<one warm encouraging sentence>",
  "is_correct_letter": <true if detected matches practice target, false otherwise, null if free-draw>
}

Scoring guide for accuracy_score:
- 90-100: Excellent calligraphy, near-professional
- 70-89:  Good shape, minor imperfections
- 50-69:  Recognisable but needs work
- 30-49:  Basic shape present, significant improvement needed
- 0-29:   Unclear or wrong letter

Be encouraging and educational, never harsh. Focus on what the student did well."""

    user_prompt = f"""Please analyse this handwritten Arabic letter.

{practice_context}
The 28 Arabic letters are: {letters_hint}

Look carefully at the shape, proportions, dot placement, and stroke quality.
Return ONLY the JSON response."""

    response = client.chat.completions.create(
        model="meta-llama/llama-4-scout-17b-16e-instruct",
        messages=[
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{b64}"},
                    },
                    {"type": "text", "text": user_prompt},
                ],
            },
        ],
        temperature=0.3,
        max_tokens=800,
    )

    raw = response.choices[0].message.content.strip()
    # Strip markdown fences if model wrapped in ```json
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    return json.loads(raw)


def canvas_has_content(canvas_result) -> bool:
    """Return True if the user actually drew something on the canvas."""
    if canvas_result is None or canvas_result.image_data is None:
        return False
    arr = np.array(canvas_result.image_data)
    # Alpha channel > 10 means there are non-transparent pixels (ink)
    return bool((arr[:, :, 3] > 10).any())


# ─── Main layout ─────────────────────────────────────────────────────────────
left_col, right_col = st.columns([1, 1], gap="large")

# ── Left: canvas + controls ──────────────────────────────────────────────────
with left_col:
    if mode == "Practice Mode":
        pl = st.session_state.practice_letter
        pinfo = LETTERS_MAP[pl]
        st.markdown(
            f"""<div class="card">
              <div class="card-title">Practice This Letter</div>
              <div class="letter-display">{pl}</div>
              <div style="text-align:center; margin-top:.5rem;">
                <span class="badge badge-gold">{pinfo['name_english']}</span>
                <span class="badge badge-gold arabic-text">{pinfo['name_arabic']}</span>
              </div>
              <div class="tip-box">{pinfo['description']}</div>
            </div>""",
            unsafe_allow_html=True,
        )

    st.markdown('<div class="card"><div class="card-title">Drawing Canvas — Write Here</div>', unsafe_allow_html=True)
    st.markdown('<div class="canvas-wrapper">', unsafe_allow_html=True)

    canvas_result = st_canvas(
        fill_color="rgba(255,255,255,0)",
        stroke_width=stroke_width,
        stroke_color=stroke_color,
        background_color=canvas_bg,
        height=340,
        width=420,
        drawing_mode="freedraw",
        key=f"canvas_{st.session_state.canvas_key}",
        display_toolbar=True,
    )

    st.markdown("</div></div>", unsafe_allow_html=True)

    col_check, col_clear = st.columns(2)
    with col_check:
        check_btn = st.button("🔍 Check My Letter", use_container_width=True)
    with col_clear:
        if st.button("🗑️ Clear Canvas", use_container_width=True):
            st.session_state.canvas_key += 1
            st.session_state.result = None
            st.rerun()

# ── Right: results ───────────────────────────────────────────────────────────
with right_col:
    if check_btn:
        if not canvas_has_content(canvas_result):
            st.warning("Please draw a letter on the canvas first!")
        elif not os.environ.get("GROQ_API_KEY"):
            st.error("GROQ_API_KEY not found. Add it to your .env file.")
        else:
            target = st.session_state.practice_letter if mode == "Practice Mode" else None
            img = Image.fromarray(canvas_result.image_data.astype("uint8"), "RGBA")

            with st.spinner("Analysing your Arabic handwriting..."):
                try:
                    result = analyze_drawing(img, target)
                    st.session_state.result = result

                    # Save to history
                    st.session_state.history.append({
                        "letter": result.get("detected_letter", "?"),
                        "name":   result.get("letter_name_english", ""),
                        "score":  result.get("accuracy_score", 0),
                    })
                except json.JSONDecodeError:
                    st.error("The AI returned an unexpected response. Please try again.")
                    st.session_state.result = None
                except Exception as e:
                    st.error(f"Analysis failed: {e}")
                    st.session_state.result = None

    result = st.session_state.result

    if result:
        detected   = result.get("detected_letter", "?")
        det_en     = result.get("letter_name_english", "")
        det_ar     = result.get("letter_name_arabic", "")
        confidence = result.get("confidence", 0)
        accuracy   = result.get("accuracy_score", 0)
        is_correct = result.get("is_correct_letter")

        # ── Score card ──────────────────────────────────────────────────────
        acc_color = "badge-green" if accuracy >= 70 else "badge-gold" if accuracy >= 40 else "badge-red"
        correct_badge = ""
        if is_correct is True:
            correct_badge = '<span class="badge badge-green">✓ Correct Letter</span>'
        elif is_correct is False:
            correct_badge = '<span class="badge badge-red">✗ Wrong Letter</span>'

        st.markdown(f"""
        <div class="card">
          <div class="card-title">Detection Result</div>
          <div style="display:flex; align-items:center; gap:1.5rem; flex-wrap:wrap;">
            <div>
              <div class="letter-display-small">{detected}</div>
              <div style="text-align:center; font-size:.9rem; color:var(--text-muted);">{det_ar} · {det_en}</div>
            </div>
            <div style="flex:1; min-width:160px;">
              <div class="score-wrap">
                <div class="score-label"><span>Accuracy</span><span>{accuracy}%</span></div>
                <div class="score-bar"><div class="score-fill" style="width:{accuracy}%"></div></div>
              </div>
              <div class="score-wrap">
                <div class="score-label"><span>Confidence</span><span>{confidence}%</span></div>
                <div class="score-bar"><div class="score-fill" style="width:{confidence}%; background:linear-gradient(90deg,#5C6BC0,#7986CB);"></div></div>
              </div>
              <div style="margin-top:.5rem;">{correct_badge}</div>
            </div>
          </div>
        </div>
        """, unsafe_allow_html=True)

        # ── Reference forms ─────────────────────────────────────────────────
        if detected in LETTERS_MAP:
            linfo = LETTERS_MAP[detected]
            forms = linfo["position_forms"]
            st.markdown(f"""
            <div class="card">
              <div class="card-title">Correct Forms — {det_en}</div>
              <div class="forms-grid">
                <div class="form-cell">
                  <div class="form-label">Isolated</div>
                  <div class="form-letter">{forms.get('isolated','—')}</div>
                </div>
                <div class="form-cell">
                  <div class="form-label">Initial</div>
                  <div class="form-letter">{forms.get('initial','—')}</div>
                </div>
                <div class="form-cell">
                  <div class="form-label">Medial</div>
                  <div class="form-letter">{forms.get('medial','—')}</div>
                </div>
                <div class="form-cell">
                  <div class="form-label">Final</div>
                  <div class="form-letter">{forms.get('final','—')}</div>
                </div>
              </div>
            </div>
            """, unsafe_allow_html=True)

        # ── Feedback ─────────────────────────────────────────────────────────
        feedback  = result.get("overall_feedback", "")
        strengths = result.get("strengths", [])
        improves  = result.get("improvements", [])
        tips      = result.get("specific_tips", [])
        encourage = result.get("encouragement", "")

        st.markdown(f"""
        <div class="card">
          <div class="card-title">AI Feedback</div>
          <p style="color:var(--text-muted); font-size:.92rem; line-height:1.6;">{feedback}</p>
        </div>
        """, unsafe_allow_html=True)

        if strengths:
            badges = "".join(f'<span class="badge badge-green">✓ {s}</span>' for s in strengths)
            st.markdown(f'<div class="card"><div class="card-title">Strengths</div>{badges}</div>', unsafe_allow_html=True)

        if improves:
            badges = "".join(f'<span class="badge badge-red">✗ {s}</span>' for s in improves)
            st.markdown(f'<div class="card"><div class="card-title">Areas to Improve</div>{badges}</div>', unsafe_allow_html=True)

        if tips:
            tips_html = "".join(f'<div class="tip-box">💡 {t}</div>' for t in tips)
            st.markdown(f'<div class="card"><div class="card-title">Tips for Improvement</div>{tips_html}</div>', unsafe_allow_html=True)

        if encourage:
            st.markdown(f"""
            <div class="card" style="border-color:rgba(255,213,79,.4); background:rgba(255,213,79,.05); text-align:center;">
              <p style="font-family:'Amiri',serif; font-size:1.15rem; color:var(--gold-light);">✨ {encourage}</p>
            </div>
            """, unsafe_allow_html=True)

    else:
        # Placeholder when no result yet
        st.markdown("""
        <div class="card" style="text-align:center; padding:3rem 1rem;">
          <div style="font-size:4rem; margin-bottom:1rem;">✍️</div>
          <p style="color:var(--text-muted); font-size:1rem;">
            Draw an Arabic letter on the canvas<br>then press <strong style="color:var(--gold);">Check My Letter</strong>
          </p>
        </div>
        """, unsafe_allow_html=True)

# ─── Full alphabet reference chart ──────────────────────────────────────────
st.markdown("---")
st.markdown("### 📖 Arabic Alphabet Reference")

tab_chart, tab_detail = st.tabs(["Letter Grid", "Letter Detail"])

with tab_chart:
    cols = st.columns(7)
    for i, letter in enumerate(LETTERS_LIST):
        info = LETTERS_MAP[letter]
        col = cols[i % 7]
        with col:
            st.markdown(
                f"""<div class="letter-cell" title="{info['name_english']}">{letter}</div>
                <div style="text-align:center;font-size:.65rem;color:var(--text-muted);margin-top:.2rem;">{info['name_english']}</div>""",
                unsafe_allow_html=True,
            )

with tab_detail:
    chosen = st.selectbox(
        "Select a letter to view details",
        LETTERS_LIST,
        format_func=lambda l: f"{l} — {LETTERS_MAP[l]['name_english']} ({LETTERS_MAP[l]['name_arabic']})",
    )
    if chosen:
        info = LETTERS_MAP[chosen]
        d1, d2 = st.columns([1, 2])
        with d1:
            st.markdown(f"""
            <div class="card" style="text-align:center;">
              <div class="letter-display">{chosen}</div>
              <div style="margin-top:.5rem;">
                <span class="badge badge-gold arabic-text">{info['name_arabic']}</span>
                <span class="badge badge-gold">{info['name_english']}</span>
                <span class="badge badge-gold">{info['name_urdu']}</span>
              </div>
            </div>
            """, unsafe_allow_html=True)

            forms = info["position_forms"]
            st.markdown(f"""
            <div class="forms-grid" style="margin-top:.8rem;">
              <div class="form-cell"><div class="form-label">Isolated</div><div class="form-letter">{forms.get('isolated','—')}</div></div>
              <div class="form-cell"><div class="form-label">Initial</div><div class="form-letter">{forms.get('initial','—')}</div></div>
              <div class="form-cell"><div class="form-label">Medial</div><div class="form-letter">{forms.get('medial','—')}</div></div>
              <div class="form-cell"><div class="form-label">Final</div><div class="form-letter">{forms.get('final','—')}</div></div>
            </div>
            """, unsafe_allow_html=True)

        with d2:
            st.markdown(f"""
            <div class="card">
              <div class="card-title">Description</div>
              <p style="color:var(--text-muted); line-height:1.7;">{info['description']}</p>
            </div>
            <div class="card">
              <div class="card-title">Common Mistakes</div>
              <div class="tip-box" style="border-color:var(--error);">⚠️ {info['common_mistakes']}</div>
            </div>
            <div class="card">
              <div class="card-title">Tips</div>
              <div class="tip-box">💡 {info['tips']}</div>
            </div>
            """, unsafe_allow_html=True)

            if info.get("similar_letters"):
                sims = "".join(f'<span class="badge badge-gold">{l}</span>' for l in info["similar_letters"])
                st.markdown(f'<div class="card"><div class="card-title">Similar Letters</div>{sims}</div>', unsafe_allow_html=True)
