# Deploy to Vercel

One Vercel project serves everything:

- **Front end**: `web/` is built with Vite (`npm run build`) and served as static files from `web/dist`.
- **API**: `api/index.py` is one Python serverless function. It runs `app/server.py` (unchanged) and starts the
  starter-pack mock API inside the same function on a loopback port, so `/api/*` behaves like local dev.
- **Mock data**: vendored in `deploy/starter/` (synthetic only; `answer-keys/` deliberately excluded).

## Steps (about 3 minutes)

1. vercel.com → **Add New… → Project** → import `madsad87/qwell-second-conversation-agent` (branch with this PR, or `main` once merged).
2. Leave Framework Preset as **Other**; `vercel.json` sets install, build, and output. Root directory: repo root.
3. Optional env vars (Settings → Environment Variables): `ANTHROPIC_API_KEY` for Claude drafting.
   `MOCK_API_URL` / `QWELL_BACKEND_URL` only if you host those elsewhere. Never prefix keys with `NEXT_PUBLIC_`/`VITE_`.
4. **Deploy**. Check `https://<your-app>.vercel.app/api/health` returns `{"ok": true, ...}`.

CLI alternative: `npm i -g vercel && vercel --prod` from the repo root.

## Limits (what's cut)

- State (clock, approvals, mock outbox) lives in memory and `/tmp` of a warm function instance. A cold start,
  or a request served by a second instance, resets the demo. Use **Reset demo** before presenting.
- Madison's agent service (`backend/service.py`) is not run as its own server; the dashboard uses its
  routing/guardrails in-process, as it does locally without `QWELL_BACKEND_URL`.
- Local dev is unchanged: `cd web && npm run dev`.
