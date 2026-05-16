# ✍️ Arabic Handwriting Checker — مدرب الخط العربي

An AI-powered educational web app where users draw Arabic letters on a canvas and receive instant calligraphy feedback from a vision LLM.

## Features

- **Free Draw Mode** — Write any Arabic letter, AI identifies it
- **Practice Mode** — App shows a target letter, you trace and get scored
- **Accuracy & Confidence Scores** with animated progress bars
- **All 28 Arabic Letters** — reference chart with all positional forms (isolated / initial / medial / final)
- **AI Feedback** — strengths, areas to improve, and actionable tips
- **RTL Arabic text** rendered in Amiri / Noto Naskh Arabic fonts
- **Practice History** tracked per session in the sidebar
- **Gold/Amber calligraphy theme** — warm scholarly aesthetic

## Tech Stack

| Layer | Tech |
|-------|------|
| UI | Streamlit |
| Drawing | streamlit-drawable-canvas |
| AI Vision | Groq API (Llama 4 Scout vision) |
| Image | Pillow, NumPy |
| Fonts | Amiri, Noto Naskh Arabic (Google Fonts) |

## Quick Start

```bash
# 1. Clone
git clone https://github.com/Ub207/arabic-handwriting-checker
cd arabic-handwriting-checker

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up API key
cp .env.example .env
# Edit .env and add your GROQ_API_KEY from https://console.groq.com/

# 4. Run
streamlit run app.py
```

## Project Structure

```
arabic-handwriting-checker/
├── app.py                        # Main Streamlit app
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── .streamlit/
│   └── config.toml               # Dark gold theme
└── arabic_data/
    └── letters_reference.json    # All 28 Arabic letters with metadata
```

## Deploying to Streamlit Cloud

1. Push to GitHub
2. Go to [share.streamlit.io](https://share.streamlit.io)
3. Connect repo → set **main file** to `app.py`
4. Under **Secrets**, add:
   ```toml
   GROQ_API_KEY = "your_key_here"
   ```
5. Deploy

## API Key

Get a **free** Groq API key at [console.groq.com](https://console.groq.com). The app uses `meta-llama/llama-4-scout-17b-16e-instruct` which is a vision-capable model.

## Arabic Letters Coverage

All 28 letters of the Arabic alphabet: ا ب ت ث ج ح خ د ذ ر ز س ش ص ض ط ظ ع غ ف ق ك ل م ن ه و ي

Each letter includes:
- All four positional forms
- English / Arabic / Urdu names
- Shape description
- Common mistakes
- Drawing tips
- Similar letters

## License

MIT
