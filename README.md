# ahmedabad-job-alert

A lightweight Python script that checks for new WordPress, HubSpot, Front-End, Web Developer, and Technical SEO job openings in **Ahmedabad, India** (plus Gujarat/Remote) and sends them directly to your Telegram.

It runs automatically every 3 hours via GitHub Actions and tracks already-sent jobs in `seen_jobs.json` so you never get duplicate alerts.

---

## Project Structure

```text
ahmedabad-job-alert/
├── main.py                        # Entry point (--test and full run)
├── config.py                      # Environment config, keywords, and filters
├── notifier.py                    # Telegram Bot API message sender
├── storage.py                     # Reads/writes seen_jobs.json
├── companies.json                 # Ahmedabad company career page URLs
├── seen_jobs.json                 # Tracks already-notified job IDs/URLs
├── requirements.txt               # Python dependencies
├── .env.example                   # Template for local secrets
├── .gitignore                     # Ignores .env and Python cache files
├── sources/
│   ├── __init__.py
│   ├── adzuna.py                  # Adzuna India API fetcher
│   └── careers.py                 # Career page scraper (requests + BeautifulSoup)
└── .github/
    └── workflows/
        └── job-alert.yml          # Runs every 3 hours on GitHub Actions
```

---

## Beginner Setup Guide

### Step 1: Create a Telegram Bot & Get Your Chat ID

1. Open Telegram and search for **@BotFather**.
2. Send `/newbot` and follow the prompts to name your bot.
3. Copy the **Bot Token** BotFather gives you (this is your `TELEGRAM_BOT_TOKEN`).
4. Open a chat with your new bot and click **Start** (or send `/start`).
5. To get your **Chat ID** (`TELEGRAM_CHAT_ID`):
   - Message **@userinfobot** on Telegram — it will reply with your numeric `Id`, **or**
   - Visit `https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getUpdates` in your browser after messaging your bot and look for `"chat":{"id":123456789}`.

### Step 2: Get Free Adzuna API Keys

1. Go to [developer.adzuna.com](https://developer.adzuna.com/) and sign up for a free account.
2. Create an application to get your **App ID** (`ADZUNA_APP_ID`) and **App Key** (`ADZUNA_APP_KEY`).

### Step 3: Add Real Company Career Pages

Open `companies.json` and replace the 5 placeholder entries with real Ahmedabad web/digital agency career page URLs:

```json
[
  {
    "company": "Your Target Agency",
    "url": "https://example-agency.in/careers",
    "location": "Ahmedabad, Gujarat"
  }
]
```

> **Note:** Do not add LinkedIn, Naukri, or Indeed URLs — they are intentionally blocked.

### Step 4: Run Locally

1. **Install Python dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
2. **Create your local `.env` file:**
   Copy `.env.example` to `.env` and fill in your real values:
   ```env
   TELEGRAM_BOT_TOKEN=123456:ABC-DEF...
   TELEGRAM_CHAT_ID=987654321
   ADZUNA_APP_ID=your_app_id
   ADZUNA_APP_KEY=your_app_key
   ```
3. **Send a test Telegram message:**
   ```bash
   python main.py --test
   ```
   You should receive a sample job alert on Telegram within a few seconds.
4. **Run the full job check:**
   ```bash
   python main.py
   ```

---

## Step 5: Automate with GitHub Actions (Free)

1. Push this project to a GitHub repository (make sure `.env` is **not** committed — `.gitignore` already excludes it).
2. In your GitHub repository, go to **Settings → Secrets and variables → Actions → New repository secret** and add these 4 secrets:
   - `TELEGRAM_BOT_TOKEN`
   - `TELEGRAM_CHAT_ID`
   - `ADZUNA_APP_ID`
   - `ADZUNA_APP_KEY`
3. Go to the **Actions** tab, select **Ahmedabad Job Alert**, and click **Run workflow** to test it manually.
4. From then on, it will run automatically every 3 hours and commit any newly seen job IDs to `seen_jobs.json`.
