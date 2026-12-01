# YouTube Master Agent — Cloud Starter

A mobile-accessible Streamlit app. Claude plans a simple clip order; FFmpeg on the cloud server normalizes and joins the clips, optionally mixes background music, and adds an SRT subtitle track.

## Deploy from an Android phone

1. Sign in to GitHub and create a **new public repository** (example: `youtube-master-agent`). The source code is public; do not put API keys in these files.
2. Upload these project files to the repository, keeping `.streamlit/config.toml` in the `.streamlit` folder:
   - `app.py`
   - `requirements.txt`
   - `packages.txt`
   - `.streamlit/config.toml`
3. Open https://share.streamlit.io/ and sign in with GitHub.
4. Choose **Create app**, select your repository, branch `main`, and main file `app.py`, then deploy.
5. In the app's settings, open **Secrets** and add:
   ```toml
   ANTHROPIC_API_KEY = "your-key"
   CLAUDE_MODEL = "claude-sonnet-4-5"
   ```
   Keep the key private. Never add it to GitHub files, chat messages, screenshots, or the app's visible text.
6. Restart/redeploy the app. Open its `streamlit.app` URL in Chrome on Android and use the dashboard.

## Important limits
- Streamlit Community Cloud is free to deploy, but shared resources and app availability are limited. Apps may sleep after inactivity and can hit resource limits.
- Streamlit's default file upload limit is 200 MB per file.
- This starter limits each project to 5 clips and each clip to 200 MB.
- Temporary cloud disk is not permanent storage. Download your finished video before leaving the app.
- API usage may cost money. Ask a parent/guardian to handle any paid API account, key, or billing.
- This is not a full AI film editor. It does not generate video footage, automatically transcribe speech, create animated captions, or upload to YouTube. It only creates a basic montage from clips you supply.
- Use only footage, music, and voices you own or have permission to use.

## Files
- `app.py`: Streamlit dashboard and editing workflow.
- `requirements.txt`: Python dependencies.
- `packages.txt`: Linux FFmpeg dependency.
- `.streamlit/config.toml`: upload configuration.
