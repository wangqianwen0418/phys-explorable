# PHYS 4001 explorables

Interactive homework pages for PHYS 4001 (Analytical Mechanics, University of Minnesota).

| Page | Folder | Live URL |
|---|---|---|
| HW 11 P4, the Coriolis sharpshooter | `spin/` | https://qianwen.info/phys-explorable/spin/ |
| HW 13 P4, normal modes | `beads/` | https://qianwen.info/phys-explorable/beads/ |

Each page is one self-contained HTML file: inline CSS and JavaScript, no build step, no packages. The pages send student responses and tutor questions to a Google Apps Script web app. The web app writes rows to a Google Sheet and passes tutor questions on to Claude.

```
browser ──► GitHub Pages (this repo, public)
   └── POST ──► Apps Script web app ──► Google Sheet (responses)
                    └── holds ANTHROPIC_API_KEY ──► Claude API (tutor)
```

## Already set up

The backend is live. **No need to run `SETUP.md`**: it builds everything from scratch, and is kept for rebuilding under a different account.

- **Google Sheet** with the `submissions`, `practice`, `tutor` and `survey` tabs.
- **Apps Script web app** bound to that Sheet, running `apps-script/Code.gs`. The Claude API key and the usage limits are in its Script Properties.
- **`config.js`** holds the web app URL.
- **GitHub Pages** serves the root of the `master` branch.

## First-time setup

1. Clone the repo:

   ```sh
   git clone https://github.com/wangqianwen0418/phys-explorable.git
   ```

2. Nothing to install. You need Python 3 only to run a local server and the `text-edits/` scripts.
3. Ask the maintainer for the access you need:
   - **Push access to this repo**, to publish page changes.
   - **Editor access to the Google Sheet**, only if you'll read responses or change `Code.gs`. You open the Apps Script project from the Sheet: **Extensions → Apps Script**.

   You never need the Claude API key itself.

## Run a page locally

From the repo root:

```sh
python3 -m http.server 8000
```

Then open http://localhost:8000/spin/ or http://localhost:8000/beads/. Serve from the root, because the pages load `../config.js`.

> **Local pages talk to the live backend.** With `config.js` as committed, whatever you do locally writes rows to the class Sheet, and each tutor message is billed to the course's API key.
>
> - **For layout, text and physics work**, set `ENDPOINT: ""` in `config.js`. The page skips logging and the tutor is turned off. Undo it before you commit (`git checkout config.js`).
> - **To test logging or the tutor**, enter an ID that is clearly a test, such as `devtest1`, so its rows are easy to filter out of the Sheet. If the Sheet has a `roster` tab, the tutor answers only IDs on it, so add your test ID there.

The page saves a student's work in the browser's localStorage, under their ID. Use a new ID, or clear site data, to start fresh.

## Publish a change

| You changed | How it goes live |
|---|---|
| `spin/index.html`, `beads/index.html` or `config.js` | Push to `master`. GitHub Pages updates in about a minute. Students get it the next time they load the page. |
| `apps-script/Code.gs` | Not automatic. Paste the whole file into the Apps Script editor and save. Then **Deploy → Manage deployments → ✎ Edit → Version: New version → Deploy**. This keeps the same URL. Don't use **New deployment**: it makes a new URL, which you'd have to put in `config.js`. |

The copy of `Code.gs` in this repo is the reference. Commit it whenever you deploy a change, so the two stay the same.

Pages change for students as soon as you push. While an assignment is open, don't rename the localStorage keys (such as `spinrange.code.play.<id>`). A renamed key hides the work students have already typed.

## Text edits from a collaborator

`text-edits/` lets someone edit a page's wording without touching its code.

```sh
python3 text-edits/extract.py      # writes <page>-text.html and <page>-blocks.json for both pages
# Send text-edits/<page>-text.html. They edit the text between the BEGIN/END markers and send it back.
python3 text-edits/merge.py spin   # or: beads, all
git diff                           # review before committing
```

- Merge any edits you're waiting on before you run `extract.py` again. It overwrites both files.
- If `merge.py` stops with an error, the page changed after extraction. Run `extract.py` again and reapply the edits.
- The mirror doesn't cover text in attributes (`placeholder=`, `title=`) or text the JavaScript writes (hints, quiz questions). Ask for those changes by email.

## Add a new page

1. Put it in its own folder at the repo root (`<name>/index.html`). Load `../config.js` the way the existing pages do.
2. Give it a `PAGE` id in its `DEPLOY_CONFIG` line. Add that id to `PAGES` in `Code.gs` and deploy a new version. The web app rejects pages that aren't on that list.
3. If a collaborator will edit its text, add the folder name to `PAGES` in `text-edits/extract.py`.

## Never commit the API key

Everything in this repo is public, including `config.js`. The Claude API key lives only in Apps Script → Project Settings → Script Properties.

## Files

| Path | What it is |
|---|---|
| `spin/index.html` | HW 11 P4 page |
| `beads/index.html` | HW 13 P4 page |
| `config.js` | Web app URL, shared by both pages |
| `apps-script/Code.gs` | The web app: logging, tutor relay, gradebook menu |
| `text-edits/` | Text-editing mirrors and the `extract.py` / `merge.py` scripts |
| `SETUP.md` | From-scratch deployment guide, plus what each Sheet tab records |
