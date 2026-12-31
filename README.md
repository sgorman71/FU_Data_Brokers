# FU_Data_Brokers

A self-hosted Docker container with a web interface and built-in scheduler for running **[f\*ck_data_brokers.py](https://github.com/gary23w/f-ck_data_brokers)** automatically on your own schedule.

<p align="center">
  <a href="https://github.com/sgorman71/fu-data-brokers/actions/workflows/ci.yml"><img alt="CI status" src="https://img.shields.io/github/actions/workflow/status/sgorman71/fu-data-brokers/ci.yml?branch=main&amp;label=CI"></a>
  <a href="https://github.com/sgorman71/fu-data-brokers/actions/workflows/docker-publish.yml"><img alt="release build status" src="https://img.shields.io/github/actions/workflow/status/sgorman71/fu-data-brokers/docker-publish.yml?label=release%20build"></a>
  <a href="https://github.com/sgorman71/fu-data-brokers/pkgs/container/fu_data_brokers"><img alt="image GHCR" src="https://img.shields.io/badge/image-GHCR-007ec6"></a>
  <a href="LICENSE"><img alt="license MIT" src="https://img.shields.io/badge/license-MIT-5555aa"></a>
</p>

## Dashboard

**Replies & Brokers** shows the most recent request for each broker. **Email drafted** and **Form pending** identify work still waiting on you. **Deletion confirmed** means the broker reported deletion. A reply that reports only an opt-out or no matching record has its own status. Skipped brokers stay under **Skipped**. The API keeps its original `status` and `status=asked` filter for existing clients. Use `stage` and `stage_label` for the detailed status and pass the stage key to the status filter.

The **Dark mode** switch beside Refresh follows your device preference until you choose a theme. Your choice is stored in the browser. Changing themes or filtering the registry leaves requests and sending settings untouched.

## Maintaining this fork

This fork follows [the original Docker wrapper](https://github.com/jsanderstechnologies/FU_Data_Brokers). It supports the packaged Python application and comma-separated additional addresses. Sending requests discloses the identifiers in each letter to its recipient. Review the drafts before sending.

[Sync Docker wrapper](.github/workflows/sync-wrapper.yml) merges the wrapper's main branch on Sundays at 12:17 UTC. Conflicts or changes to workflow files stop the push for manual review. Check failed runs in Actions and resolve them in a branch. You can also run the sync manually on main.

The stable fork baseline is **v1.0.0-sg.1**. The script version in the dashboard belongs to the underlying Python project and can differ from the wrapper version. A baseline does not imply an available image.

The release workflow pulls the current Python application and broker lists when an approved version tag is pushed. It tests the wrapper and runs a container smoke check before publishing. A separate [managed pipeline](.github/workflows/delivery.yml) builds every new main commit for Linux AMD64, including wrapper syncs. It tests the image with disposable data and external networking disabled. Only successful mainline builds advance the private production digest. SHA tags never move the stable release aliases. The package name remains `ghcr.io/sgorman71/fu_data_brokers` so existing installations can keep their image references.

The managed stack polls its private manifest every ten minutes. Keep the existing authenticated web access, /data mount and scheduling. Verify the running digest and /health after a deployment. Restore the previous compatible digest in the private manifest to roll back. Never start a second scheduler on the same data. The weekly inventory skips automatic deletion when the running image cannot be independently verified.


---

## Contributors & Attribution

See [CONTRIBUTORS.md](CONTRIBUTORS.md) for the full list of project contributors:

| Contributor | Role |
|---|---|
| **[@jsanderstechnologies](https://github.com/jsanderstechnologies)** | Project Creator & Maintainer |
| **[Garrett Stimpson](https://garrettstimpson.ca) ([@gary23w](https://github.com/gary23w))** | Original Author of [`f*ck_data_brokers.py`](https://github.com/gary23w/f-ck_data_brokers) |
| **Antigravity** | AI Development Assistant (Google DeepMind) — Docker container, web UI, scheduler, tests, and CI/CD workflows |
| **Gemini 4 Neon** | AI Model (Google DeepMind) — Architecture, code generation, testing, and documentation |

### Upstream Credits

This project is a Dockerized web wrapper and scheduler built around the original open-source script **`f*ck_data_brokers.py`**:

- **Original Script Author**: **[Garrett Stimpson](https://garrettstimpson.ca)** ([@gary23w](https://github.com/gary23w))
- **Original Repository**: **[gary23w/f-ck_data_brokers](https://github.com/gary23w/f-ck_data_brokers)** (MIT License)
- **Managed Service Option**: If you prefer a fully managed "set it and forget it" service instead of self-hosting, check out Garrett's service at **[Agent Garrett](https://agent.garrettstimpson.ca/remove)**.
- **Public Data Broker Registries**: The underlying broker registry data bundled and fetched by `f*ck_data_brokers.py` comes from official public government records:
  - [California Privacy Protection Agency (CPPA) Data Broker Registry](https://cppa.ca.gov/data_broker_registry/)
  - [Oregon Division of Financial Regulation Data Broker Registry](https://dfr.oregon.gov/business/licensing/data-broker-registry)
  - [Texas Secretary of State Data Broker Registry](https://www.sos.state.tx.us/statdoc/data-brokers.shtml)

If you find this tool useful, please consider starring the [original upstream repository](https://github.com/gary23w/f-ck_data_brokers) as well!

---

## About the Project

Data brokers buy, aggregate, and resell personal data — names, addresses, phone numbers, relatives, and browsing profiles — often without your knowledge. Over 700 companies have registered with US state governments admitting that selling personal data is their business.

`f*ck_data_brokers.py` turns that public registry into automated legal deletion and opt-out letters tailored to the privacy law where you live (CCPA, US state privacy laws, PIPEDA, Quebec Law 25, GDPR, UK GDPR, LGPD, Australian Privacy Act, Swiss FADP, Mexico LFPDPPP, South Africa POPIA, Japan APPI, and more).

**FU_Data_Brokers** wraps `f*ck_data_brokers.py` inside a lightweight multi-architecture Docker container (`linux/amd64` and `linux/arm64`) and adds:

- **Web-Based Profile & Mail Setup**: Configure your full legal name, email address(es), city/region, jurisdiction, and optional SMTP/IMAP app password from your browser without touching the CLI or editing JSON files.
- **Flexible Built-in Scheduler**: Run `fuck_data_brokers.py auto` on a **Daily**, **Weekly** (choose specific weekdays), **Monthly**, **Interval** (every *N* hours/days), or **Custom 5-field Cron** schedule in any IANA timezone — complete with a live preview of the next 5 upcoming runs.
- **Full Automation Control**: Toggle batch size (`--limit`), automatic SMTP sending (`--send`), and read-only IMAP reply checking (`--inbox`), or trigger on-demand runs anytime.
- **Interactive Outbox & Web Forms Manager**:
  - Review drafted deletion letters, open them directly in your mail app or Gmail, copy fields with one click, mark them sent, or dispatch them via SMTP.
  - **Web Forms** distinguishes direct forms, broker redirects and bounced emails. Open Broker Form uses the upstream request-specific link when available. Review the destination before entering details.
  - **Check Requirements** reads one broker page. **Check All Forms** refreshes every pending form sequentially, including locally skipped cards. The server contacts each site using its saved URL, without filling fields or submitting forms. The tab can close during a run. Results persist with each request and disappear if the link changes. Restarting the container interrupts unfinished checks. Retry unavailable pages individually.
  - Treat results as a preview. Dynamic pages, later steps and verification requirements may be missed. Manual review means the page was inaccessible or the checker could not identify a privacy form. An ID warning never triggers an automatic report.
  - **More actions → Skip for Now** moves a card to **Skipped on this browser**. Use **More actions → Restore** there to undo. Only references are saved locally. Counts and follow-ups stay unchanged.
  - Confirm **Report ID Requirement** only if the form actually requires photo ID. This records the demand and may queue an email. Use **Mark Submitted** only after submitting the form yourself.
- **Reply Analyzer & Broker Directory**:
  - Paste broker replies to classify excuses, automatically draft legal rebuttals or final notices, and teach new classification phrases.
  - Search all 700+ brokers and platforms, skip/unskip specific companies before letters are drafted, add custom brokers, and refresh the live registry.
- **Request Tracking, Escalations & Console Logs**: Track every request's timeline, generate overdue reminders (`chase`), view regulator complaint instructions, and inspect full stdout/stderr logs from every scheduled or manual run.

### What This Tool Will Never Do

Inherited directly from `f*ck_data_brokers.py`:

- Never requests or sends your street address, birthday, phone number, or government ID.
- Never clicks links inside broker emails.
- Never attempts to bypass CAPTCHAs.
- Never sends duplicate requests to the same broker.
- Never uploads your profile or state anywhere outside your container volume.

---

## Requirements

- [Docker Engine](https://docs.docker.com/engine/install/) and [Docker Compose v2](https://docs.docker.com/compose/install/) (`docker compose`)
- An email address (a dedicated free Gmail, Outlook, Yahoo, or iCloud mailbox is recommended so broker replies stay out of your primary inbox)

---

## Installation with Docker Compose

Pre-built multi-architecture images (`linux/amd64` and `linux/arm64`) are automatically built and published to GitHub Container Registry:

```
ghcr.io/sgorman71/fu_data_brokers:latest
```

### Option 1: Quick Install from GHCR (Recommended — No Clone Needed)

Create a directory for the stack, download `docker-compose.yml` and `.env.example`, and start the container:

```bash
mkdir -p fu-data-brokers && cd fu-data-brokers
curl -fsSLO https://raw.githubusercontent.com/sgorman71/fu-data-brokers/main/docker-compose.yml
curl -fsSLO https://raw.githubusercontent.com/sgorman71/fu-data-brokers/main/.env.example
cp .env.example .env
```

*(Optional)* Edit `.env` to set your timezone (`TZ`), host port (`PORT`), network binding (`BIND_HOST`), or optional web UI password (`WEB_AUTH_PASS`).

Start the container:

```bash
docker compose up -d
```

Open the web interface in your browser:

```
http://127.0.0.1:8080
```

### Option 2: Clone Repository & Build Locally

If you prefer to inspect the source code and build the image yourself:

```bash
git clone https://github.com/sgorman71/fu-data-brokers.git
cd fu-data-brokers
cp .env.example .env
docker compose -f docker-compose.yml -f docker-compose.build.yml up -d --build
```

### Option 3: Inline `docker-compose.yml` (Portainer / Dockge / NAS)

You can also paste the compose file directly into Portainer, Dockge, Unraid, or Synology Container Manager:

```yaml
services:
  fu-data-brokers:
    image: ghcr.io/sgorman71/fu_data_brokers:latest
    container_name: fu-data-brokers
    restart: unless-stopped
    ports:
      - "127.0.0.1:8080:8080" # Change to "8080:8080" for LAN access (enable WEB_AUTH_PASS!)
    environment:
      TZ: "America/Chicago"   # Set to your IANA timezone
      WEB_AUTH_USER: "admin"
      WEB_AUTH_PASS: ""       # Recommended if accessible over LAN
      FDB_SMTP_PASS: ""       # Optional: email App Password (can also be entered in the Web UI)
    volumes:
      - ./data:/data
```

---

## First-Time Setup Guide

Once the container is running at `http://127.0.0.1:8080`:

### 1. Enter Your Profile (`Profile & Mail` tab)

1. Enter your **Full Legal Name** (first and last), **Primary Email Address**, optional **Additional Email Addresses** (comma-separated on current upstream versions, shared with request recipients), and your **City / State / Country**.
2. Select **Where You Live** to choose the privacy law quoted in your deletion letters (the UI shows the exact statute, response deadline, and regulator for your jurisdiction).
3. Massachusetts residents using **Another US state** can enter **MA** or **Massachusetts** in the region field and select **Use Massachusetts privacy wording**. This optional setting applies to standard email and form drafts created manually or by the scheduler. It cites [M.G.L. c. 214, § 1B](https://malegislature.gov/Laws/GeneralLaws/PartIII/TitleI/Chapter214/Section1b). The 30-day reply request is voluntary. The existing follow-up schedule stays the same.
4. Click **Save Profile**. The wording preference defaults to off and persists in `/data/app_config.json`.

To update existing unsent drafts, open **Outbox & Forms** and choose **Regenerate Drafts**. Check the counts and sample, then select **Replace drafts** or **Cancel**. If the queue changes, preview again. The app blocks regeneration when it would drop requests or change queued follow-ups. Regeneration preserves sent requests and does not send mail or submit forms. Pause scheduled sending first if you want time to review the results.

### 2. Optional: Configure Email Credentials (`Profile & Mail` tab)

Before sending through the dashboard, review your drafts and select **Review privacy warning**. Confirming saves the upstream acknowledgment in persistent state. It starts no run and leaves your schedule unchanged. An enabled schedule can send on the next run. **Revoke permission** blocks future dashboard send runs even after earlier sends. Old send history alone does not grant permission. Draft-only runs and inbox checks remain available.

The lower of the saved automation limit and the requested batch size caps initial emails per run, including queued drafts. Follow-ups are additional. To try one initial email, pause the schedule and choose **Schedule & Run → Batch Limit → 1 → Send Queued Only**. This sends real mail.

You have two ways to send letters:

- **Manual Sending (Zero Mail Setup)**: Leave the App Password blank. When the script runs, drafted letters appear in the **Outbox & Forms** tab with one-click *Open in Mail App*, *Open in Gmail*, and copy buttons. Click **Mark Sent** once you've sent them.
- **Automated Sending & Reply Reading (`--send` / `--inbox`)**:
  1. Enable **2-Step Verification** on your email account (a dedicated free mailbox is recommended).
  2. Create an **App Password** in your email provider's security settings:
     - **Gmail**: Google Account -> Security -> 2-Step Verification -> App passwords
     - **Outlook / Hotmail / Live**: Microsoft Account -> Security -> Advanced security options -> App passwords
     - **Yahoo**: Account Security -> Generate app password
     - **iCloud**: Apple Account -> Sign-In and Security -> App-Specific Passwords
     - **Custom provider**: Expand *Custom SMTP / IMAP Server Overrides* to specify your SMTP host, port (`587` STARTTLS or `465` SMTPS), username, and IMAP host.
  3. Enter the App Password in the Web UI (stored locally in `/data/app_config.json` with `0600` permissions and never returned to the browser) **or** pass it via `FDB_SMTP_PASS` in `.env`.
  4. Click **Test SMTP** and **Test IMAP** to verify connectivity before enabling automated runs.

### 3. Configure Your Schedule (`Schedule & Run` tab)

1. Toggle the schedule switch to **Enabled**.
2. Pick your frequency (**Daily**, **Weekly**, **Monthly**, **Interval**, or **Custom Cron**), time of day, and **Timezone** (or click **Use Browser TZ**).
3. Check the **Next 5 Scheduled Runs Preview** and click **Save Schedule**.
4. Under **What Each Scheduled Run Does**, set your batch limit (`--limit`, default `20` letters per run) and choose whether scheduled runs should also pass `--send` and/or `--inbox`, then click **Save Automation Options**.
5. Click **Run Script Now** to test a run immediately and inspect the output in **Requests & Logs**.

---

## Configuration Reference

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `IMAGE_TAG` | `latest` | Docker image tag to pull from GHCR (e.g. `latest` or `1.0.0`). |
| `BIND_HOST` | `127.0.0.1` | Host interface to bind. Set to `0.0.0.0` to expose on your LAN. |
| `PORT` | `8080` | Host port mapped to the container's web interface. |
| `TZ` | `UTC` | Default container and scheduler timezone (IANA format, e.g. `America/New_York`). |
| `WEB_AUTH_USER` | `admin` | Username when HTTP Basic Auth is enabled. |
| `WEB_AUTH_PASS` | *(empty)* | Set a strong password to protect the entire web UI and API with HTTP Basic Auth. `/health` remains accessible for Docker healthchecks. |
| `FDB_SMTP_PASS` | *(empty)* | Optional email App Password. Overrides any password saved in the Web UI and keeps it out of `app_config.json`. |
| `FDB_SMTP_HOST` | *(auto)* | Custom SMTP server hostname (auto-detected for Gmail, Outlook, Yahoo, iCloud). |
| `FDB_SMTP_PORT` | `587` | Custom SMTP port (`465` automatically enables implicit SSL/SMTPS). |
| `FDB_SMTP_SSL` | *(empty)* | Set to `1` to force implicit SSL/SMTPS on any port. |
| `FDB_SMTP_USER` | *(profile email)* | Custom SMTP/IMAP login username if different from your profile email. |
| `FDB_IMAP_HOST` | *(auto)* | Custom IMAP server hostname (defaults to SMTP host with `smtp` -> `imap`). |
| `LOG_LEVEL` | `INFO` | Python log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`). |

### Persistent Data Layout (`/data`)

All container state lives inside the mounted `./data:/data` volume:

```text
data/
├── app_config.json     # Schedule, automation flags, and optional mail settings (chmod 600)
├── runs.json           # Recent scheduled and manual execution history & logs (chmod 600)
└── fdb/                # FDB_HOME managed directly by fuck_data_brokers.py
    ├── state.json      # Your profile, broker list, skip list, and deletion requests (chmod 600)
    └── outbox/
        ├── send.html   # Upstream clickable send page (also served at /outbox/send.html)
        ├── forms.html  # Upstream web-forms helper page (also served at /outbox/forms.html)
        └── *.eml       # Draft email files
```

### Updating the Container

After a release, back up the mounted data and confirm your selected image tag before updating.

```bash
docker compose pull
docker compose up -d
```

If you built locally from source:

```bash
git pull
docker compose -f docker-compose.yml -f docker-compose.build.yml build --no-cache
docker compose -f docker-compose.yml -f docker-compose.build.yml up -d
```

All your data in `./data` is preserved across updates.

### Security & Privacy Notes

- **Localhost by default**: `docker-compose.yml` binds to `127.0.0.1:8080` so the UI is only reachable from the host machine unless you explicitly change `BIND_HOST=0.0.0.0`.
- **Protect LAN / remote deployments**: If exposing the web UI on your local network or behind a reverse proxy (Caddy, Nginx Proxy Manager, Traefik), set `WEB_AUTH_PASS` in `.env` and terminate TLS/HTTPS at your reverse proxy.
- **Non-root execution**: The container starts briefly to ensure `/data` permissions match, then drops privileges via `gosu` to unprivileged `appuser` (UID `1000`).
- **Password redaction**: Configured SMTP passwords are never returned by any API endpoint and are automatically scrubbed from captured script run logs.

---

## Automated Builds & Repository Workflows

This repository includes three GitHub Actions workflows under `.github/workflows/`:

1. **[CI (`.github/workflows/ci.yml`)](.github/workflows/ci.yml)** — Runs on pull requests targeting `main` and on branch pushes, including `main`.
   - Clones `gary23w/f-ck_data_brokers` and runs the Python unit & integration test suite.
   - Verifies frontend JavaScript syntax and validates both Docker Compose files.
   - Builds the Docker image and runs a live container smoke test (`/health`, `/`, `/api/meta`, and non-root UID check).
2. **[Build and Publish Docker Image (`.github/workflows/docker-publish.yml`)](.github/workflows/docker-publish.yml)** — Runs only when a version tag is pushed. The first check requires a stable numeric tag (`vMAJOR.MINOR.PATCH`) or stable fork tag (`vMAJOR.MINOR.PATCH-sg.N`, with N starting at 1).
   - Runs all unit/integration tests and the container smoke test first.
   - Builds and pushes multi-architecture (`linux/amd64`, `linux/arm64`) images to `ghcr.io/sgorman71/fu_data_brokers`.

3. [Sync Docker wrapper](.github/workflows/sync-wrapper.yml) runs weekly as described above.

### Release checklist

1. Make the proposed version the first versioned heading in [CHANGELOG.md](CHANGELOG.md), for example `## [1.0.0-sg.1]`. Preview the intended image tags offline with `python3 scripts/release-tags.py v1.0.0-sg.1`. Review the exact commit on `main`, its CI results, the upstream revision and the target GHCR package. Confirm that the approved release includes updating the existing `latest` tag.
2. Obtain explicit approval for an unused version and a commit on main before creating its tag. Only the initial run can publish. Replacing a tag or rerunning a job cannot publish. A fork tag such as `v1.0.0-sg.1` publishes `1.0.0-sg.1`, `latest` and a commit-specific tag, leaving numeric aliases untouched. A numeric tag such as `v1.2.3` publishes `1.2.3`, `1.2`, `1`, `latest` and a commit-specific tag.
3. Verify the workflow results, both platform images and the published digest. Deployment requires separate approval.

---

## Local Development & Testing

```bash
git clone https://github.com/sgorman71/fu-data-brokers.git
cd fu-data-brokers
git clone --depth 1 https://github.com/gary23w/f-ck_data_brokers.git upstream

python -m venv .venv
# Linux / macOS:
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
DATA_DIR=./data .venv/bin/python -m app.server

# Windows (PowerShell):
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python -m unittest discover -s tests -v
$env:DATA_DIR = ".\data"; .\.venv\Scripts\python -m app.server
```

---

## License

This project is licensed under the **MIT License** — see [LICENSE](LICENSE) for details.

The underlying script [f\*ck_data_brokers.py](https://github.com/gary23w/f-ck_data_brokers) by **Garrett Stimpson ([@gary23w](https://github.com/gary23w))** is also licensed under the **MIT License**. Data broker registry lists originate from official public government records published by California, Oregon, and Texas and are not covered by the MIT License.

### Troubleshooting failed runs

Unexpected HTTP failures return a generic 500 response. For a scheduled run, check whether another run was active or a pre-check failed. Review the profile, consent and automation settings before retrying. New execution exceptions and timeouts omit exception text and partial process output from history. Existing records and ordinary script output can still contain private information. Keep them out of public reports.
