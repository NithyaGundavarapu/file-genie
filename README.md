# file-genie

An AI assistant that finds the exact file you're describing — across Google Drive and files you upload — and offers to proofread and correct it. Built with Streamlit and the Claude API, designed to run as a hosted website rather than something you run locally.

## What it does

Type what you're looking for in plain English ("the internship report PDF", "my cloud computing slides") and file-genie:

1. Searches your connected Google Drive and/or files you've uploaded this session, using Claude with real tool-use (it actively lists and previews candidates rather than a hand-written keyword match)
2. Shows you the matching file with a one-line explanation of why it matched, and lets you download it
3. Can proofread it and propose corrections (spelling, grammar, clarity), which you can edit before saving

## Architecture

```mermaid
flowchart LR
    U[Browser] --> A[Streamlit app]
    A --> C[Claude API - tool-use agent]
    C --> D[Google Drive / Docs API]
    C --> L[Uploaded files, this session]
    A --> DL[Corrected file download]
```

## Honest limitations

- **Local files are opt-in per visit, not silent background access.** A hosted website cannot browse your computer's filesystem on its own — you upload the files/folder you want searched each session (open the folder, select all, upload). The AI still does all the finding from there; you never browse them yourself.
- **PDF corrections produce a new Word document**, not an in-place edit of the original PDF — PDF internal layout can't be reliably reconstructed.
- **Rich formatting (bold, headings, styles) isn't guaranteed to survive** a correction round-trip on Google Docs or `.docx` files in this version — the corrected copy is laid out as a new document.
- **Google sign-in doesn't persist across browser sessions** — you reconnect Drive each new visit.
- Streamlit Community Cloud's free tier sleeps after inactivity; the first visit after a while needs a manual "wake up" click before the app boots.

## Setup

This has three account-level pieces. Do them in this order — the Google Cloud step needs the Streamlit Cloud app's URL, so Streamlit Cloud comes first.

### 1) Anthropic API key

Get one at [console.anthropic.com](https://console.anthropic.com) (billed per use).

### 2) Deploy to Streamlit Community Cloud (get your app's URL)

1. Push this repo to your own GitHub account (already done if you're reading this from the deployed repo).
2. Sign in to [share.streamlit.io](https://share.streamlit.io) with GitHub.
3. Deploy this repo, `app.py` as the entrypoint, and **choose a fixed custom subdomain** — this fixes your app's URL (`https://your-app-name.streamlit.app`), which you'll need in step 3.
4. In the app's **Settings → Secrets**, add at minimum:
   ```toml
   ANTHROPIC_API_KEY = "sk-ant-..."
   ```
   The app works with just this — Google Drive is optional and can be added later without redeploying.

### 3) Google Drive integration (optional)

1. In the [Google Cloud Console](https://console.cloud.google.com), create a project.
2. Enable the **Google Drive API** and **Google Docs API**.
3. Configure the OAuth consent screen: **External**, keep it in **Testing** mode (no verification needed for personal use — up to 100 test users).
4. Create an **OAuth Client ID** (type: Web application). Add your Streamlit app's URL from step 2 as an **Authorized redirect URI**, exactly (including no trailing slash if your app URL has none).
5. Back in Streamlit Cloud's **Settings → Secrets**, add:
   ```toml
   GOOGLE_CLIENT_ID = "your-client-id.apps.googleusercontent.com"
   GOOGLE_CLIENT_SECRET = "your-client-secret"
   GOOGLE_REDIRECT_URI = "https://your-app-name.streamlit.app"
   ```
6. Reboot the app from Streamlit Cloud's app menu so it picks up the new secrets.

## Local development

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      # fill in ANTHROPIC_API_KEY at minimum
streamlit run app.py
```

## Running tests

```bash
pip install pytest
python -m pytest tests/ -v
```

Tests cover the Streamlit-independent modules (document editors, local file storage) with mocked data — they don't require an API key or Google credentials.

## Project structure

```
app.py                      # entrypoint: page config, theme, OAuth callback, routing
modules/
  auth_google.py            # Google OAuth 2.0 web flow
  drive_client.py           # Drive v3 + Docs v1 API wrapper
  local_files.py            # session-uploaded files, wrapped into the same shape as Drive files
  claude_agent.py           # Claude tool-use search loop + one-shot correction call
  editors/                  # per-format read/write helpers (docx, text, pdf)
  ui/                       # theme CSS + search/correction views
```

## License

[MIT](LICENSE)
