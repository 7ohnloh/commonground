# CLAUDE.md

Instructions for Claude Code in this repo. Several people work on the same files at once, each with their own Claude Code, so follow these rules even if the user doesn't mention them.

## What this project is

CommonGround is a proof of concept for SUTD x SIA. It compares what experts write and what the public says about Singapore buildings across 10 values. Read `README.md` for the scope. In short: a map of award-winning buildings, three deep dives with real data (Fortune Centre, Marina Bay Sands, Touching Eden House), 3D models of those three, and an Award trends page. Keep changes within that scope. Don't add a backend, a database, scheduled scraping or new frameworks.

Stack: Vite + React + TypeScript. React is only a wrapper. The page itself is plain JavaScript in `src/artifact/`:

- `markup.html`: page structure, injected once by `src/App.tsx`
- `app.js`: all page logic inside `initArtifact()`, organised in sections that start with `// ---- Name ----`
- `artifact.css`: styles, layered (later rules override earlier ones)
- `data/*.json`: data the page imports
- `src/deepdive/`: the 3D viewer (React + three.js), shown inside `#siteViewerMount`

Run with `npm run dev` (http://localhost:5173). Check `npm run build` passes before you say the work is done.

## Rules for the shared files

`markup.html`, `app.js` and `artifact.css` are edited by several people on separate branches. Your goal is a diff that touches as few lines outside your own feature as possible, so the pull request merges without conflicts.

1. **Work out which section the task belongs to before you edit,** and stay inside it:
   - Map: `app.js` from the top-level map setup through `// ---- Building of the day ----`, the coverage and tiers code under `// ---- additions ... ----`, and `#hero3` / the map stage in `markup.html`
   - Building page: `// ---- Sentiment page ----` in `app.js`, `#sentimentView` in `markup.html`, and `src/deepdive/`
   - Award trends: from `// ---- Award trends ----` through `// ---- Winner directory ... ----` in `app.js`, `#awardsView` in `markup.html`, plus `data/awards.json` and `data/eras.json`

   If the task needs changes outside its section, stop and tell the user which lines and why. Don't make the change yourself.
2. **Never reformat, reorder or tidy these files.** Don't run Prettier or ESLint `--fix` on them. Don't change indentation, quote style or semicolons. Don't move, rename or split functions, and don't "clean up" code you weren't asked to touch. Leave existing comments alone.
3. **CSS: only add, at the end of `artifact.css`,** under a banner comment such as `/* ==== Award trends: <what this adds> ==== */`. Scope every selector to its section (`#awardsView ...`, `#sentimentView ...`, `#hero3 ...`). Don't edit or delete rules that already exist. If an old rule gets in the way, override it with a more specific selector at the end of the file.
4. **Ask the user before touching shared code.** That means: the imports, state `S`, `DIMS`, helpers such as `$` and `pct`, `route()` and hash routing, `// ---- Shared classification ----`, `// ---- Views ----`, `src/App.tsx`, `src/main.tsx`, `index.html`, `vite.config.ts`, `package.json` (new dependencies included). Every section depends on this code. Keep the change as small as possible, keep existing behaviour working for the other sections, and name the change in the pull request description so the team knows.
5. **Edit `src/artifact/data/cg.json` carefully, and only when the task needs it.** It is the hand-kept master list of buildings. It is not pipeline output: `pipeline/build_buildings.py` and `pipeline/scrape_expert.py` read it. Change only the buildings and fields the task needs. Never regenerate, re-sort or reformat the whole file, and never change building ids. Ask the user before you add a new field. Where you can, handle it in code instead (for example, a list of ids inside your section).
6. **Don't rename or remove element ids or classes** that another section or `src/deepdive/` might use. Search the repo for an id before you change it.
7. **Old files:** `public/data/awards.json`, `mentions.json` and `summary.json` are sample data the site no longer reads. Don't build on them. The real awards are in `src/artifact/data/awards.json`.

## Git

- Never commit to `main`. Work on a branch named `<name>/<feature>` (e.g. `shan/award-trends`). Before you start, run `git pull origin main` and merge `main` into the branch.
- Commit and push only when the user asks. Keep commits small, with messages saying what changed in plain words.
- Open a pull request into `main`. The person who opened it merges it, but only when the user says to. Before merging:
  1. Merge the latest `main` into the branch again.
  2. If there are conflicts, keep the other people's changes as well as yours. Never resolve a conflict by throwing away someone else's code. If you can't tell how to combine two changes, stop and ask the user.
  3. Run `npm run build` and open the site to check that the map, a building page and Award trends still load.
  4. Merge, then delete the branch.
- Before every commit, check `git diff --stat`. If files outside the task's section show up, or a shared file changed by hundreds of lines, stop and tell the user.

## Privacy and data

- Never commit `.env`, API keys or `pipeline/raw/`.
- Never store reviewer names. Keep personal names inside comments blanked (`pipeline/filter_basic.py` does this). This is required by PDPA.
- **Touching Eden House is a private home.** Never add its street address, exact coordinates, real footprint, real neighbouring buildings or photos of the house that show where it is. Its 3D model is illustrative on purpose, and on the map it sits at planning-area level only.
- Don't present placeholder numbers as real. If you add sample data, mark it as sample.
