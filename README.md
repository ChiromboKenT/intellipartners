# Intellipartners

Production CI/CD uses [GitHub Releases and HTTPS polling](#release-from-github-actions-over-https).

Read [Agent.MD](Agent.MD) for the product brief. This repo contains the React frontend, a Flask lead-capture API and a private worker for lead notifications and follow-up reporting.

## Set up the repository

If working from the existing folder without Git metadata, create an empty private GitHub repository, then run the following from this project folder. Inspect the staged files before committing, especially secrets and generated files.

```sh
git init -b main
git add .
git diff --cached --stat
git commit -m "Set up Intellipartners website"
git remote add origin git@github.com:OWNER/REPOSITORY.git
git push -u origin main
```

For a fresh checkout use `git clone git@github.com:OWNER/REPOSITORY.git`. Use Node 22.12 or newer in the Node 22 line, npm, Python 3.11+ and MySQL or compatible MariaDB. Run:

```sh
npm ci
npm run lint
npm run build
npm run dev
```

### Local API

Create a virtual environment with `python -m venv .venv`. Activate it with `.venv\Scripts\Activate.ps1` on PowerShell or `source .venv/bin/activate` on Bash. Install dependencies and start Flask:

```sh
python -m pip install -r api_backend/requirements.txt
python -m flask --app api_backend/app run
```

For a new database import `api_backend/schema.sql` and then `api_backend/lead_operations.sql`. For an existing installation, back up MySQL and import only `lead_operations.sql`. Confirm `audit_requests` uses InnoDB before switching traffic so lead and notification writes can commit together. Resolve any existing leads that need follow-up before cutover. Historical leads are included in reports but are not automatically emailed. Use a private `api_backend/.env` with these keys:

```dotenv
DB_HOST=localhost
DB_NAME=intelln5c4h2_leads
LEAD_IP_HASH_KEY=
DB_USER=
DB_PASS=
SMTP_HOST=
SMTP_PORT=465
SMTP_USER=
SMTP_PASS=
NOTIFY_TO=
SEND_LEAD_RECEIPT=0
```

Generate LEAD_IP_HASH_KEY with `openssl rand -hex 32` and store it privately in the API .env before taking submissions. Production and the new-install schema require a 64-character ip_hash.

Vite proxies `/api` to port 5000. Keep outbound processing disabled in a developer environment unless using a test SMTP server. The request endpoint persists the lead and its queued jobs in one transaction and returns a reference.

## Connect cPanel and deploy

1. In **Git Version Control**, clone the private repository into a directory outside the domain document root, for example `~/repositories/intellipartners`. Configure a repo-scoped, read-only SSH deploy key if the host needs one and verify its Git host key. Use **Update from Remote** to pull a reviewed release. Keep the Git checkout and application secrets outside the public directory.
2. In **Manage My Databases**, select the existing intelln5c4h2_leads database and assign a dedicated app user. Follow the [existing-table checks and support-table import](CPANEL-HTTPS-DEPLOYMENT.md#3-prepare-cpanel-for-the-first-release), including the required LEAD_IP_HASH_KEY configuration. Grant the app user the data privileges it needs for runtime. Use the full cPanel-prefixed database and username in the environment.
3. In **Setup Python App**, use at least Python 3.11, set the application root to `api_backend` outside the document root, mount the domain at `/api`, use `passenger_wsgi.py` as the startup file and `application` as the entry point. If the host exposes **Application Manager**, use its WSGI/Passenger flow. Record the exact virtual environment Python path shown by cPanel.
4. Copy `app.py`, `passenger_wsgi.py`, `lead_jobs.py` and `requirements.txt` from the approved checkout to the application root. Run `/absolute/virtualenv/bin/python -m pip install -r requirements.txt` from that root. Set the environment values in a private `.env` there and run `chmod 600 .env`. The API and cron worker both load that file. Restart Passenger from cPanel.
5. With the same Git revision, run `npm ci && npm run build` on a machine with Node. Upload the **contents** of `dist` into your domain's document root. Upload the new `assets` before replacing `index.html`. Preserve the host-managed `api/`, `.well-known/`, and any existing hosting directives. Merge the rules from `public/.htaccess` if needed so requests under `/api` reach Passenger. Build locally if the host does not provide a compatible Node version.
6. Start the cron jobs below, verify HTTPS and `GET /api/health`, then submit one agreed test enquiry. Check that the reference exists in MySQL, appears in the team inbox and is visible to the report command. Record rollback points for the frontend assets, backend files and database backup.

The Git clone and deployment steps use the host interfaces. [cPanel Git Version Control](https://docs.cpanel.net/cpanel/files/git-version-control/) · [cPanel Python WSGI setup](https://docs.cpanel.net/knowledge-base/web-services/how-to-install-a-python-wsgi-application/)

## Lead operations and feedback loop

In these examples, replace both absolute paths with those shown in your cPanel account. Use **Advanced → Cron Jobs** and set the cron email to a monitored operations mailbox. Keep cron output out of the web root. [cPanel Cron Jobs](https://docs.cpanel.net/cpanel/advanced/cron-jobs/)

| Schedule | Command | Outcome |
| --- | --- | --- |
| Every 5 minutes | `/absolute/virtualenv/bin/python /absolute/api_backend/lead_jobs.py drain` | Send the team alert and optional customer receipt. Back off failed jobs and preserve exhausted ones for manual retry. |
| At 08:00 daily | `/absolute/virtualenv/bin/python /absolute/api_backend/lead_jobs.py report` | Report seven-day lead volume, response time and bookings by workflow, plus overdue enquiries and the delivery backlog. |
| Every 15 minutes, using your monitoring service | `GET https://intellipartners.co.za/api/health` | Verify HTTPS and Passenger availability. Configure an alert in the monitoring service. A successful response checks the web process. Use the report command to verify database access and delivery backlog. |

Use `lead_jobs.py mark IP-REFERENCE responded` after the first human reply. Update the same reference to `qualified`, `booked` or `closed` as the enquiry progresses. It keeps the first-response timestamp and current stage. The report's four-hour count uses elapsed time, including weekends. Cron times use the hosting server's timezone.

If deliveries fail permanently, check SMTP credentials and sender configuration, then run `lead_jobs.py retry IP-REFERENCE team` (or `receipt`) and let the worker pick it up. Each notification has a stable message ID. An SMTP acceptance followed by a worker interruption before recording delivery can still result in a duplicate. Enable customer receipts with `SEND_LEAD_RECEIPT=1` only after verifying real outbound delivery, sender authentication and inbox placement. Keep mailbox access limited to the lead team and agree a retention schedule with the data owner.

Further integrations can use the stored audit reference as the CRM key. Start with a CRM sync that upserts records and returns disposition, then add campaign attribution and business-hours SLA escalation once there is an agreed data policy, a calendar and a nominated owner. Those integrations require a CRM and escalation destination.

## Rollback

Restore the prior frontend assets and entry file, restore the previous backend code from the approved revision and restart Passenger. Keep the additive lead operations tables and any saved leads. Pause the worker during recovery if necessary, then resume draining after confirming delivery configuration.

## Manual deployment alternative

Use the repository, database, mailbox and Python application setup above first. The commands below replace manual file copying on hosts with Terminal, Git, Bash and rsync. Build React on your workstation so cPanel only runs Passenger and the cron worker. The invoice diagram runs in the visitor's browser. The audit form is the part that requires MySQL and SMTP.

### 1. Confirm the domain and prepare recovery

In **Domains**, note the exact document root for intellipartners.co.za. Check DNS points to this hosting account and **SSL/TLS Status** shows a valid certificate. In **Backup Wizard**, back up the home directory and database before the first release. In **Email Accounts**, create the sending mailbox and use **Connect Devices** to find the TLS hostname and credentials. In **Email Deliverability**, review the domain's SPF and DKIM status.

### 2. Stage the matching frontend from Windows

Commit the deployment files and site to your private repository and push. From a clean checkout of that commit run the following in PowerShell. Set the SSH destination to your hosting account. If shell transfers are unavailable, upload the same archive with File Manager and extract it privately at the indicated revision path.

```powershell
$server = 'CPANEL_USER@SSH_HOST'
$revision = git rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or (git status --porcelain)) { throw 'Use a clean committed checkout' }
npm.cmd ci
if ($LASTEXITCODE) { throw 'Install failed' }
npm.cmd run lint
if ($LASTEXITCODE) { throw 'Lint failed' }
npm.cmd run build
if ($LASTEXITCODE) { throw 'Build failed' }
$archive = Join-Path $env:TEMP "intellipartners-$revision.tar.gz"
tar -czf $archive dist
if ($LASTEXITCODE) { throw 'Archive failed' }
ssh $server "mkdir -p ~/releases/$revision"
scp $archive "${server}:releases/$revision/site.tar.gz"
if ($LASTEXITCODE) { throw 'Upload failed' }
ssh $server "cd ~/releases/$revision && tar -xzf site.tar.gz"
```

### 3. Configure the private server paths once

In cPanel Terminal, substitute the domain document root and exact virtual environment interpreter from **Setup Python App**. The app root must be outside the public document root. Keep the private release directory and checkout outside it too.

```bash
umask 077
cat > ~/.intellipartners-deploy <<'CONFIG'
WEB_ROOT="$HOME/public_html"
API_ROOT="$HOME/api_backend"
APP_PYTHON="$HOME/virtualenv/api_backend/3.11/bin/python"
CONFIG
chmod 600 ~/.intellipartners-deploy
source ~/.intellipartners-deploy
command -v rsync
"$APP_PYTHON" --version
```

Create the private API .env using the keys above. Use the actual TLS SMTP host and port 465 for this worker. For a new database, select it in phpMyAdmin and import schema.sql followed by lead_operations.sql. Alternatively, from the private checkout use the following, replacing the two identifiers with your cPanel-prefixed values. The client prompts for the password.

```bash
mysql -u ACCOUNT_DBUSER -p intelln5c4h2_leads < api_backend/lead_operations.sql
```

For an existing database use the migration instructions above. In File Manager enable **Show Hidden Files**. Merge public/.htaccess into the domain root once, preserving hosting directives and the Passenger configuration inside api/. The release script deliberately excludes the root .htaccess.

### 4. Publish and verify

In **Git Version Control → Manage → Pull or Deploy**, select **Update from Remote** and check the displayed commit matches the staged bundle. Choose **Deploy HEAD Commit**. The checked-in .cpanel.yml calls deploy-cpanel.sh, which installs Python dependencies, copies the API and worker, signals Passenger, uploads assets and switches the entry page last. It preserves previous hashed assets for open browser sessions. You can also run `bash ./deploy-cpanel.sh` from the same checkout. [cPanel deployment guide](https://docs.cpanel.net/knowledge-base/web-services/guide-to-git-deployment/)

```bash
curl -fsS https://intellipartners.co.za/api/health
source ~/.intellipartners-deploy
"$APP_PYTHON" "$API_ROOT/lead_jobs.py" report
```

Expect a JSON health response and a database report. Open the HTTPS homepage, run the partial-delivery simulation and submit a single controlled audit request using a team-owned test address. Save its reference. Run the worker once, check the team inbox, then confirm the reference can be marked responded. The worker processes all due jobs, so perform this check in the intended environment.

```bash
"$APP_PYTHON" "$API_ROOT/lead_jobs.py" drain
"$APP_PYTHON" "$API_ROOT/lead_jobs.py" mark IP-REFERENCE responded
"$APP_PYTHON" "$API_ROOT/lead_jobs.py" report
```

### 5. Enable ongoing operations

Use **Cron Jobs** with the absolute paths and schedules in the lead operations table. Use **Track Delivery** to investigate accepted but missing email and **Metrics → Errors** or the Passenger application log for startup failures. If /api/health returns HTML, inspect the API mount and root rewrites. If the form returns 503, verify database credentials, table imports and privileges. If requests are saved but alerts are delayed, check cron output, SMTP authentication and failed jobs before retrying the affected reference.

For each update, stage the new commit's matching bundle and repeat the publish and verification steps. For rollback, use a clean private checkout of the previous known-good commit with its matching staged bundle and run its release script with the same private configuration. Restore the previous dependency versions from the environment backup if necessary. Keep saved enquiries and verify the health, report and frontend again.


## Release from GitHub Actions over HTTPS

**One-time GitHub setup.** Push this project to GitHub and protect main with the check job and code review. Create a production environment restricted to main and configure production reviewers if supported. Use Actions → Check and release to cPanel → Run workflow on main to publish manually. To publish on green main pushes too, set repository variable AUTO_DEPLOY=true. Only the publish job receives contents: write. It promotes the bundle from the same successful CI run through a draft release, then marks the complete release latest. Reserve the latest release slot for production deployments.

**One-time hosting setup.** Complete domain/SSL, Passenger, database schema, SMTP and lead-worker cron setup above. The automated path needs outbound HTTPS to GitHub API and its release asset hosts, Python 3.11+ on Linux, Bash, rsync and pip access. It builds React on the runner and needs no server-side Node, Git clone or SSH. Install the following private files with cPanel File Manager:

1. Create ~/bin and ~/.intellipartners-releases outside public_html. Upload scripts/poll-release.py and deploy-cpanel.sh into ~/bin side by side. Use LF line endings. Install both from the same reviewed revision. Cron uses these local deployment tools; update them explicitly when they change.
2. Create ~/.intellipartners-deploy with WEB_ROOT, API_ROOT and APP_PYTHON as in the private path example above. Ensure the database tables, private API .env and virtual environment already exist. Merge public/.htaccess once before the first release.
3. In ~/.intellipartners-releases/config.json set the actual GitHub repository and HTTPS site. For private repos create a fine-grained GitHub PAT restricted to this repository with Contents: read; set an expiry and rotate it before expiry. For public repositories omit token.

   ```json
   {"repository":"OWNER/REPO","site":"https://intellipartners.co.za","token":"PRIVATE_REPO_READ_TOKEN"}
   ```

4. Restrict permissions in File Manager or cPanel Terminal:

   ```bash
   chmod 700 ~/.intellipartners-releases
   chmod 600 ~/.intellipartners-releases/config.json ~/.intellipartners-deploy
   source ~/.intellipartners-deploy
   "$APP_PYTHON" --version
   "$APP_PYTHON" ~/bin/poll-release.py
   ```

   Publish the first release before running the last command. A 404 can mean there is no published release or the token cannot read the private repository. Confirm that this command prints Verified deployment, check the homepage and submit one agreed test enquiry.

5. Under **Cron Jobs**, schedule the last command every five minutes using absolute paths for the Python interpreter and poll-release.py. Set cron email to a monitored address. A successful GitHub job confirms publication. The server's ~/.intellipartners-releases/deployed records the release tag only after the served index matches the built page and /api/health returns the Flask service identity. Keep existing notification and reporting cron jobs.

Concurrent polls exit quietly; verified releases are skipped. Failed checks trigger cron output and retries. A failure after copying begins can leave part of a release live. To roll back, restore a known-good production release as GitHub's latest release (with both assets intact), or revert main and publish a new release. Verify the deployed marker and public endpoints. Database migrations remain explicit operations before release.

**Switching from SSH.** Once the HTTPS poll succeeds, disable any previous SSH deployment automation, revoke the restricted CI public key on the server and remove CPANEL_DEPLOY_KEY and obsolete SSH settings from the GitHub environment. The HTTPS path needs no GitHub-hosted cPanel credentials, OIDC setup or inbound SSH access.

