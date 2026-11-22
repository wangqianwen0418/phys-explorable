# Deploying the PHYS 4001 explorables

> **The live site is already set up.** If you're working on the pages, start with [README.md](README.md). This guide is for rebuilding everything from scratch, for example under a different Google account.

You'll set up three things:

1. A **Google Sheet** that collects students' responses.
2. A **Google Apps Script web app** attached to that Sheet. It writes rows to the Sheet and relays tutor questions to Claude. **Your Claude API key is stored here and nowhere else.**
3. A **GitHub Pages** site that serves the HTML files.

```
student's browser ──► GitHub Pages (public HTML, no secrets)
        │
        └── POST ──► Apps Script web app ──► Google Sheet (responses)
                         │
                         └── holds ANTHROPIC_API_KEY ──► Claude API (tutor)
```

## Files

| File | What it is |
|---|---|
| `spin/index.html` | HW 11 P4, the Coriolis sharpshooter |
| `beads/index.html` | HW 13 P4, normal modes |
| `config.js` | **The one place you paste the web app URL** |
| `apps-script/Code.gs` | Paste this into Apps Script (step 2) |

---

## Why not GitHub Secrets for the API key?

GitHub Secrets are only available to GitHub Actions while a build runs. If a build put the key into an HTML file, that file would be published and anyone could read the key with "View source." A page served by GitHub Pages can't keep any secret. That's why the key lives in Apps Script, which runs on Google's servers.

---

## Step 1: Create the Sheet

1. Go to [sheets.new](https://sheets.new) and name it, e.g. *PHYS 4001 Explorables, responses*.
2. Use the account you'll deploy from in step 4. See the note there about UMN accounts.

## Step 2: Add the script

1. In the Sheet: **Extensions → Apps Script**.
2. Delete what's in `Code.gs` and paste in all of `apps-script/Code.gs`. Click **Save**.
3. In the function menu at the top, choose **`setup`** and click **Run**. Google asks you to authorize the script (it needs your Sheet and external requests). Approve it.
   - If you see "Google hasn't verified this app": click **Advanced → Go to (project name)**. It's your own script.
4. Back in the Sheet you'll see four tabs: `submissions`, `practice`, `tutor`, `survey`.

## Step 3: Add your Claude API key (the placeholder)

1. Create a key at [console.anthropic.com](https://console.anthropic.com) → **API Keys**. While you're there, set a monthly **spend limit** under Billing/Limits.
2. In Apps Script: **Project Settings** (gear icon) → **Script Properties** → **Add script property**:

   | Property | Value |
   |---|---|
   | `ANTHROPIC_API_KEY` | `sk-ant-…` (your key) **(required)** |
   | `MODEL` | optional, default `claude-sonnet-5-5` |
   | `DAILY_PER_STUDENT` | optional, default `60` (tutor messages per student per day) |
   | `DAILY_TOTAL` | optional, default `3000` (all tutor API calls per day, whole class) |
   | `MAX_TOKENS` | optional, default `1500` (longest single reply) |

3. Click **Save script properties**.
4. In the editor, choose **`testClaude`** and click **Run**. Open **Execution log**: you want `200` and a short reply. A `401` means the key is wrong. A `404` mentioning the model means `MODEL` needs a current ID (see [the models page](https://platform.claude.com/docs/en/models/overview)).

## Step 4: Deploy the web app

1. In Apps Script: **Deploy → New deployment**. Click the gear next to *Select type* and choose **Web app**.
2. Set:
   - **Execute as:** *Me*
   - **Who has access:** *Anyone*
3. Click **Deploy** and copy the **Web app URL**. It looks like `https://script.google.com/macros/s/AKfy…/exec`.
4. Open `config.js` and paste it in:

   ```js
   window.DEPLOY_CONFIG = {
     ENDPOINT: "https://script.google.com/macros/s/AKfy…/exec"
   };
   ```

5. Check it: open the URL in a browser. You should see `{"ok":true,"service":"PHYS 4001 explorables",…}`.

> **UMN Google accounts:** some university Workspace accounts only offer *Anyone within University of Minnesota* instead of *Anyone*. That setting won't work here, because the pages call the web app from GitHub without a Google sign-in. If you don't see *Anyone*, ask UMN IT whether it can be enabled, or deploy from a different Google account. Before choosing an account, check UMN's rules for storing student records (FERPA): the Sheet holds Internet IDs and students' work.

> **When you change `Code.gs` later**, the live URL keeps running the old code until you choose **Deploy → Manage deployments → ✎ Edit → Version: New version → Deploy**. That keeps the same URL. Choosing **New deployment** instead gives you a new URL, which you'd have to paste into `config.js` again.

## Step 5: Publish on GitHub Pages

1. Create a repository on GitHub, e.g. `phys4001`. Public is fine: these files contain no secrets.
2. Upload the `spin/` and `beads/` folders and `config.js` to the root of the repository (keep the folder structure: `spin/index.html`, `beads/index.html`, with `config.js` beside the folders). `SETUP.md` and `apps-script/` are optional.
3. **Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `main`, folder `/ (root)` → Save.**
4. After a minute the pages are at `https://<your-username>.github.io/phys4001/spin/` and `…/phys4001/beads/`. There is no landing page — the site root shows GitHub's 404 page, which is expected. Give students the direct page URL for each assignment when you release it.

## Step 6: Test it end to end

1. Open one of the pages. Enter an Internet ID (yours).
2. Press a **Check** button in a Playground, switch a section to **Quiz** and submit an answer, then ask the tutor a question.
3. In the Sheet you should see rows in `practice`, `submissions` and `tutor` within a few seconds.

If nothing arrives, open the browser console (F12). The most common causes are a typo in `config.js`, the web app not set to *Anyone*, or editing `Code.gs` without deploying a new version.

---

## What gets recorded

Every row has the time, the student's Internet ID, `on_roster` (see below) and the page.

| Tab | One row per… | Main columns |
|---|---|---|
| `submissions` | quiz submission, and every **Mark as finished** | item, attempt number, score (e.g. `1/2`), which parts were right (`dir ✓, size ✗`), the student's question, their answer (for the code: their code, Table 2 or answers table) |
| `practice` | Playground check, Release, new fitting wavelength, **Check my code**, and each page visit | which activity, the hint the page showed, the relevant page state |
| `tutor` | tutor reply | the student's message, the tutor's reply, any page actions the tutor took, token use |
| `survey` | feedback form sent | all ratings and the comment |

Students can **submit every quiz question as often as they like**. Every attempt is a row, so you can see the history. For grading, use the menu **Explorables → Update gradebook** in the Sheet. It builds a `gradebook` tab with one row per student: the score of their **latest** attempt on each item and how many times they tried.

Quiz scores aren't shown to students; they only see that an item is finished.

## Optional: class roster

Add a tab named `roster` with a header in A1 (e.g. `internet_id`) and one Internet ID per row below it. Then:

- `on_roster` is `TRUE`/`FALSE` on every row, so typos stand out.
- Only IDs on the roster can use the tutor. Responses from other IDs are still saved.

Without a roster tab, `on_roster` is blank and anyone with a valid-looking ID can use the tutor (still capped per ID and per day).

## Costs and limits

- With the default model, a tutor message costs roughly 1–3 cents (most of it is the page's tutor instructions and live page state sent with each message). The cap of 60 messages per student per day limits the worst case; the `DAILY_TOTAL` cap limits the whole class. Check usage in the Anthropic Console.
- Counters reset at midnight Central time.
- Apps Script quotas (Google's free tier) are well above what one class needs.

## Things to know

- **Internet IDs are typed in by students, not verified.** A student could type someone else's ID. The roster catches typos, not impersonation. If this matters, treat the pages as practice and grade the homework itself.
- **Work is saved in the student's browser**, under their ID. On a different computer or browser they start with blank answers, but they get **the same quiz questions** (questions are chosen from the Internet ID). Everything they submitted is already in your Sheet.
- **The web app URL is visible in `config.js`.** Someone could send junk rows to it. The tutor caps protect your API spend; junk rows can be filtered out (e.g. with the roster).
- **Tutor messages are sent to Anthropic's API** to generate replies. Let students know the tutor is an AI and its conversations are recorded for the course.
- The Playground won't check a setup that is exactly one of the student's own quiz questions, and quiz questions never use the Playground's preset cities (except the homework shot) or bead counts.
