# Deploying the SMCP Dashboard — GitHub + Streamlit Community Cloud

**App entry point:** `dashboard/app.py`  
**Live URL format:** `https://<your-app-name>.streamlit.app`  
**Estimated time:** 15–20 minutes

---

## Prerequisites

Install these once if you haven't already:

| Tool | Download | Check if installed |
|------|----------|--------------------|
| Git | https://git-scm.com/download/win | `git --version` in PowerShell |
| GitHub account | https://github.com/signup | — |

---

## Step 1 — Create a GitHub Repository

1. Go to **https://github.com/new**
2. Fill in:
   - **Repository name:** `smcp-dashboard` (or any name you like)
   - **Visibility:** `Public` ← required for the free Streamlit Cloud tier
   - Leave "Add a README" **unchecked** (the project already has files)
3. Click **Create repository**
4. Copy the URL shown — it will look like:  
   `https://github.com/YOUR_USERNAME/smcp-dashboard.git`

---

## Step 2 — Push the Project to GitHub

Open **PowerShell** and run these commands one at a time.  
Replace `YOUR_USERNAME` with your actual GitHub username.

```powershell
# 1. Navigate to the project folder
cd "C:\Users\space\00 Claude\PROJECTS\07-Maritime-Data-Analytics"

# 2. Initialise Git (only needed once)
git init

# 3. Tell Git who you are (only needed once per machine)
git config user.email "nyairo7@gmail.com"
git config user.name "Franklin Nyairo"

# 4. Stage all files (the .gitignore will automatically exclude
#    __pycache__, visitors.db, session JSON files, node_modules, etc.)
git add .

# 5. Check what will be committed — review the list
git status

# 6. Create the first commit
git commit -m "Initial commit: SMCP Compliance Dashboard v0.1.0-alpha"

# 7. Point to your GitHub repo
git remote add origin https://github.com/YOUR_USERNAME/smcp-dashboard.git

# 8. Push to GitHub
git branch -M main
git push -u origin main
```

> **If Git asks for your GitHub password:** GitHub no longer accepts passwords
> for push. Use a **Personal Access Token** instead:
> 1. Go to https://github.com/settings/tokens/new
> 2. Select scope: `repo`
> 3. Generate token and paste it as the "password" when prompted.

---

## Step 3 — Deploy on Streamlit Community Cloud

1. Go to **https://share.streamlit.io** and sign in with your GitHub account.

2. Click **"New app"**

3. Fill in the deployment form:

   | Field | Value |
   |-------|-------|
   | Repository | `YOUR_USERNAME/smcp-dashboard` |
   | Branch | `main` |
   | Main file path | `dashboard/app.py` |
   | App URL (optional) | e.g. `smcp-dashboard` |

4. Click **"Deploy!"**

5. Streamlit Cloud will:
   - Clone your repo
   - Install packages from `dashboard/requirements.txt`
   - Launch the app (takes 1–3 minutes on first deploy)

6. Your live URL will be something like:  
   `https://smcp-dashboard.streamlit.app`

---

## Step 4 — Verify the Live App

Once deployed, check these things:

- [ ] Home page loads with the nav cards
- [ ] Sidebar is visible and cannot be collapsed
- [ ] Visitor counter shows `1` (your own visit)
- [ ] All 6 tabs are accessible from the sidebar
- [ ] "Open Function Map →" card loads the embedded HTML
- [ ] File upload works (try one of the Novia test Excel files)

---

## Updating the App After Changes

Every time you make local changes and want them live:

```powershell
cd "C:\Users\space\00 Claude\PROJECTS\07-Maritime-Data-Analytics"

git add .
git commit -m "Brief description of what changed"
git push
```

Streamlit Cloud detects the push automatically and redeploys within ~60 seconds.

---

## Important Notes for Public Hosting

### Visitor data is ephemeral on the free tier
Streamlit Community Cloud's filesystem resets when the app redeploys or
sleeps. This means **`visitors.db` is cleared on each redeploy**. For the
purposes of testing, this is fine. When you're ready for persistent analytics,
the next step is to swap the SQLite backend in `visitor_tracker.py` for a
hosted database (Supabase free tier is a good fit — ask Claude to help migrate).

### Session history is also ephemeral
Uploaded and analysed sessions (`data/sessions/*.json`) will not persist
between deploys. Again, fine for testing.

### The app is publicly accessible
Anyone with the URL can use the dashboard. The admin analytics view (visitor
report) will only appear once login is re-enabled — so your visitor data is
safe for now.

### ip-api.com geolocation
Works on Streamlit Cloud with no extra configuration. The free tier allows
45 requests/minute; because results are cached by IP, you're unlikely to
hit this limit.

---

## File Structure Pushed to GitHub

```
smcp-dashboard/                   ← repo root
├── .gitignore
├── .streamlit/
│   └── config.toml               ← dark maritime theme
├── DEPLOY.md                     ← this file
├── PROJECT_MEMORY.md
├── OUTPUTS/
│   ├── SMCP_Dashboard_Functions.html   ← needed by the app
│   └── SMCP_Learning_Module.html
├── "Novia test 2.xlsx"           ← demo upload file
└── dashboard/
    ├── app.py                    ← main app (~2258 lines)
    ├── requirements.txt
    ├── analysis/
    │   └── smcp_checker.py
    ├── components/
    │   ├── loader.py
    │   ├── styles.css
    │   └── login_styles.css
    ├── data/
    │   ├── sample_session.py
    │   ├── session_store.py
    │   ├── visitor_tracker.py
    │   └── sessions/
    │       └── .gitkeep          ← keeps empty folder in Git
    └── smcp_data/
        └── variables.py
```

---

## Troubleshooting

| Problem | Likely cause | Fix |
|---------|-------------|-----|
| `ModuleNotFoundError` | Missing package | Add to `dashboard/requirements.txt`, commit & push |
| `FileNotFoundError` for `styles.css` | Wrong working directory | Already handled via `os.path.dirname(__file__)` |
| Function Map not loading | `SMCP_Dashboard_Functions.html` not in repo | Check `.gitignore` — HTML files in OUTPUTS are included |
| App sleeps after inactivity | Free tier limitation | Visit the URL to wake it; upgrade to a paid plan to disable sleep |
| `git push` asks for password | Token required | Use a GitHub Personal Access Token (see Step 2 note) |
