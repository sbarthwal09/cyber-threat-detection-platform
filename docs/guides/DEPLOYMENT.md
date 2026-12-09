# Deployment guide

The app uses one FastAPI process, the bundled joblib model, and SQLite. The Docker image includes the demo CSV, benchmark report and figures, and serves Chart.js locally. The official raw NSL-KDD files stay outside the image.

## Run the deployment image locally

From the repository root, the shortest path is Compose:

```bash
docker compose up --build
```

Or build and run directly:

```bash
docker build -t cyber-threat-dashboard .
docker run --rm -p 127.0.0.1:3000:3000 \
  --mount source=cyber-threat-state,target=/app/state \
  -e DOWNLOAD_REPLAY_DATA=true \
  cyber-threat-dashboard
```

Open `http://127.0.0.1:3000/`. The named volume keeps the SQLite database and the optional test file across containers. If the test file is missing, startup fetches the official test split from the checksum-pinned mirror. If that fetch fails, CSV classification stays available and the dashboard explains how to enable replay. [Dataset source and checksums](../../data/README.md)

With restricted network access, download `KDDTest+.txt` manually using the data guide and mount it read-only. Add these options before the image name, leaving out `DOWNLOAD_REPLAY_DATA=true`:

```bash
--mount "type=bind,source=$PWD/data/raw/KDDTest+.txt,target=/datasets/KDDTest+.txt,readonly" \
-e TEST_DATA_PATH=/datasets/KDDTest+.txt
```

If your build network uses a custom CA, pass the trusted CA bundle using `docker build --secret id=pip_ca,src=/path/to/ca-bundle.pem -t cyber-threat-dashboard .`. BuildKit makes the CA available during dependency installation without adding it to the image.

## Environment settings

| Variable | Default or suggested value | Purpose |
| --- | --- | --- |
| `HOST` | Local `127.0.0.1`, Docker `0.0.0.0` | Interface Uvicorn listens on when started with `python -m backend`. |
| `PORT` | `3000` locally | Use your provider's injected port when available. |
| `DATABASE_URL` | Docker `sqlite:////app/state/predictions.sqlite3` | SQLite file path. An absolute path takes four slashes. |
| `MODEL_PATH` | `artifacts/best_models.joblib` | Saved, trusted model file included in the image. |
| `TEST_DATA_PATH` | Docker `/app/state/KDDTest+.txt` | Writable test file destination for a download or path to a mounted file. |
| `DOWNLOAD_REPLAY_DATA` | `false` | Set to `true` to download just the checksum-verified test file when missing. |
| `ALLOWED_ORIGINS` | Empty | Comma-separated browser origins for cross-origin API calls. Same-origin pages work with the default. |
| `DEBUG` | `false` | Keep false on hosted services so error responses stay generic. |
| `RESET_ADMIN_PASSWORD` | Empty | Set a secret to enable data clearing on a hosted URL. Direct localhost use can clear with confirmation. |
| `REPLAY_COUNT` | `24` | Default rows per replay, 1–200. The UI offers 12, 24, 50, and 100. |
| `REPLAY_INTERVAL_SECONDS` | `1.5` | Delay between rows at 1× speed. Lower it for a faster demo. |
| `UPLOAD_RATE_LIMIT` | `30` | CSV uploads per client per minute. `0` disables the limit. |

A mounted volume must be writable by the application user (UID `10001` in the Docker image). Keep one worker and one replica to keep replay and its SQLite state together. If a Docker port mapping or reverse proxy makes your browser connection appear remote, set the admin password to enable clearing. Dashboard history and uploads are available to visitors with access to the deployed URL. Use benchmark or classroom demo data there.

## Security and data notes

The server sends `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, and a same-origin Content Security Policy. The page loads only local assets, so the policy needs no CDN exceptions. CSV uploads are limited in size, rows, and requests per client; uploads remain anonymous, so treat a public deployment as a classroom demo rather than a multi-tenant service.

The model bundle is validated at startup. A missing, corrupt, or structurally invalid file produces `setup_required` (and a 503 from `/health`) instead of a crash. SQLite tables and additive indexes are created at startup, and a `schema_meta` row records the schema version; future column changes need an explicit migration. `data/predictions.sqlite3` is local and ignored by Git.

## Render

1. Put the repo on GitHub and grant Render access. In Render select **New → Web Service**, connect the repo and choose **Docker**. Use the repository root and `./Dockerfile`, or apply the included [render.yaml](../../render.yaml) blueprint.
2. Use Render's automatic Docker build and leave its Docker Command blank. The Docker equivalent is `docker build -t cyber-threat-dashboard .` and the image start command is `python -m backend`.
3. Set `HOST=0.0.0.0` and `DEBUG=false`. Use Render's `PORT` if provided or set `PORT=10000`. For replay, set `DOWNLOAD_REPLAY_DATA=true`. Keep the default Docker database path or configure your persistent disk path. Set a reset password via a Render secret if you want hosted clearing.
4. Set the **Health Check Path** to `/health`. Deploy, then use the verification checklist below.

Render Free web services sleep after an idle period and can take about a minute to wake. They have ephemeral storage and cannot attach a persistent disk. SQLite history and downloaded test data can disappear on sleep, restart or redeploy. A paid service with a persistent disk mounted at `/app/state` can retain both. Check plan limits before the faculty demo. [Render Docker](https://render.com/docs/docker) · [Render free limits](https://render.com/docs/free) · [Render disks](https://render.com/docs/disks)

## Railway

1. Create a project from the GitHub repository. Railway detects the root `Dockerfile`; the included [railway.json](../../railway.json) sets the builder and health check. Leave the start-command override blank to use `python -m backend`.
2. Set `HOST=0.0.0.0`, `DEBUG=false`, and optionally `DOWNLOAD_REPLAY_DATA=true`. Keep Railway's `PORT` value. Enable public networking and generate a domain.
3. Set the deployment health-check path to `/health`. If your plan permits a persistent volume, mount it at `/app/state`; the default database and replay paths already point there. Otherwise expect SQLite history to be temporary.
4. Deploy and run the verification checklist against the generated domain.

Railway meters usage. Free or trial limits, sleep behaviour, volume availability, and any charges depend on the current plan and account. Check the pricing page and usage dashboard before relying on it for an always-available demo. [Railway Dockerfiles](https://docs.railway.com/guides/dockerfiles) · [Railway volumes](https://docs.railway.com/guides/volumes) · [Railway pricing](https://railway.com/pricing)

## Verify

1. Open `/health` and confirm HTTP 200 and `model_ready: true`. Check `replay_ready` if you requested the test file.
2. Upload the demo CSV and confirm the Overview totals, threat feed, and Alerts page all reflect the new predictions. Open an alert and check that its stored class scores appear, then reload the alert URL to confirm the deep link.
3. Open Model performance and verify the tables, per-class scores, and figures load. Where replay is enabled, choose a row count, start a run, pause and resume, then stop it.
4. In Alerts, choose a page size, add a filter, remove its chip, sort by confidence, and export the result.
5. If you configured a persistent volume, confirm the alert history survives a restart. Export a filtered report before any reset or redeploy when the filesystem is ephemeral.
