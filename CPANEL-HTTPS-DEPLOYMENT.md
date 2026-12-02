# Deploy Intellipartners from GitHub Actions to Afrihost cPanel

Use this runbook for the React website and its Flask audit-request API on intellipartners.co.za. Commands marked **workstation** run on your computer. Commands marked **cPanel Terminal** run in the terminal opened from your hosting dashboard.

GitHub builds and tests each candidate. An approved release contains the built site and backend from one commit. Every five minutes, cPanel checks GitHub over outbound HTTPS, downloads the latest production release, verifies its checksum, installs it and checks the public site. A green publish job means the files are available. The hosting account records the live release after verification.

## 1. Gather the account-specific values

| Value | Where to find it |
| --- | --- |
| GitHub repository | Copy the exact OWNER/REPO from your repository URL. |
| Domain document root | In cPanel **Domains**, find intellipartners.co.za and copy its document root. |
| Home directory | Run `printf '%s\n' "$HOME"` in cPanel Terminal. Examples below use /home/intelln5c4h2. |
| Application interpreter | Copy the Python virtual environment path shown by **Setup Python App**. Use its bin/python executable. |
| Database identity | Use the existing database intelln5c4h2_leads. Record the assigned runtime username and password separately. |
| Mailbox settings | In **Email Accounts → Connect Devices**, find the TLS hostname and authenticated mailbox. The worker uses SMTP over TLS on port 465. |

Confirm you have File Manager, Terminal, Cron Jobs, a Python 3.11+ Passenger app, MySQL and rsync. The account needs outbound access to GitHub, GitHub release asset hosts, Python package downloads and its mail server. Node runs on GitHub. External SSH, SSH deploy keys, OIDC and Oracle OCIDs are unnecessary for this path.

## 2. Prepare the GitHub repository

**Workstation.** If starting from the existing project folder without Git metadata, create an empty private repository on GitHub. From the project folder run the following, substituting the real HTTPS remote:

```powershell
git init -b main
git add .
git diff --cached --stat
git commit -m "Add Intellipartners site and HTTPS release pipeline"
git remote add origin https://github.com/OWNER/REPO.git
git push -u origin main
```

If the repository already exists, work from its checkout and submit the current project changes through the usual branch and pull request process. Before committing, check that .env files, GitHub tokens, SSH private keys and database backups are excluded.

In repository **Settings → Environments**, create **production**. Restrict production deployment to main. Enable reviewer approval where your GitHub plan supports it. Protect main and require the **check** CI job. Allow GitHub Actions to create releases through the workflow's scoped contents-write permission. Leave the repository variable AUTO_DEPLOY unset while commissioning the first release.

For a **private** repository, generate a fine-grained GitHub personal access token. Select the correct resource owner, grant access only to this repository, and give **Contents: Read-only**. Complete any organisation approval and record the expiry date. cPanel uses this token to download releases. The publishing workflow uses its own GitHub-provided token.

## 3. Prepare cPanel for the first release

1. Use **Backup Wizard** to back up the current site and database. Check SSL/TLS for the public domain.
2. In **Manage My Databases**, select **intelln5c4h2_leads**. Assign the runtime user SELECT, INSERT and UPDATE privileges on that database. Use an administrative login for the one-time support table import.
3. In **phpMyAdmin**, select **intelln5c4h2_leads → SQL** and run the read-only checks below. Keep the existing **audit_requests** table and its rows. Skip schema.sql on this account.

   ```sql
   SELECT DATABASE();
   SHOW CREATE TABLE intelln5c4h2_leads.audit_requests;
   SHOW TABLES FROM intelln5c4h2_leads LIKE 'lead_notifications';
   SHOW TABLES FROM intelln5c4h2_leads LIKE 'lead_feedback';
   ```

   Production is confirmed as InnoDB with utf8mb4_unicode_ci. Its auto-increment id and unique 24-character reference_code support the current insert. Field limits are 120 characters for full name and role, 160 for email and company, 100 for workflow and 60 for monthly volume. The existing status enum defaults to new. The worker records follow-up stages separately in lead_feedback. Current submissions leave roi_snapshot NULL.

   The existing ip_hash is CHAR(64) NOT NULL with no default. Configure LEAD_IP_HASH_KEY before enabling the form. New records store a 64-character keyed digest of the connection peer address.

   Import [lead_operations.sql](api_backend/lead_operations.sql) into the selected database. It creates only missing lead_notifications and lead_feedback tables. If either already exists, compare its full definition with the file; CREATE TABLE IF NOT EXISTS does not upgrade an existing definition. Verify reference_code character sets and collations are compatible across the three tables for the worker joins.

4. In **Setup Python App**, create a Python 3.11+ application rooted at api_backend outside the public directory. Set the URL to intellipartners.co.za/api, startup file to passenger_wsgi.py and entry point to application. Record the interpreter path.
5. In File Manager, show hidden files. Create .env in the private API root and enter the actual values below. Set permissions to 600. Existing installations should edit their existing file and retain their credentials.

```dotenv
DB_HOST=localhost
DB_NAME=intelln5c4h2_leads
DB_USER=YOUR_PREFIXED_DB_USER
DB_PASS=YOUR_DB_PASSWORD
SMTP_HOST=YOUR_TLS_MAIL_HOST
SMTP_PORT=465
SMTP_USER=YOUR_SENDING_MAILBOX
SMTP_PASS=YOUR_MAILBOX_PASSWORD
NOTIFY_TO=info@intellipartners.co.za
SEND_LEAD_RECEIPT=0
```

Generate a private key in cPanel Terminal with `openssl rand -hex 32` and add `LEAD_IP_HASH_KEY=YOUR_GENERATED_VALUE` to the API .env. Keep it on the hosting account. Restart Passenger after configuration changes.

6. Merge the rules from [public/.htaccess](public/.htaccess) into the domain root's .htaccess. Keep the host-generated Passenger directives and existing api/ directory. The release script preserves them. Confirm inbound requests to /api reach Passenger.
7. For email delivery, check the sending domain in **Email Deliverability**. Keep customer receipts disabled until team notifications have been tested.

## 4. Install the private deployment tools

**cPanel Terminal.** Create the directories:

```bash
umask 077
mkdir -p "$HOME/bin" "$HOME/.intellipartners-releases"
chmod 700 "$HOME/.intellipartners-releases"
command -v bash rsync
```

**File Manager.** Upload [scripts/poll-release.py](scripts/poll-release.py) and [deploy-cpanel.sh](deploy-cpanel.sh) side by side into ~/bin. Keep their original names and Linux LF line endings. These two files stay on the host between releases. Upload updated copies together when the deployment tooling changes.

Create ~/.intellipartners-deploy with the following contents. Replace the example paths with the values from step 1. WEB_ROOT must identify this domain's actual public directory.

```bash
WEB_ROOT="$HOME/public_html"
API_ROOT="$HOME/api_backend"
APP_PYTHON="$HOME/virtualenv/api_backend/3.11/bin/python"
```

Create ~/.intellipartners-releases/config.json in File Manager. Paste this template, then replace OWNER/REPO and the token. For a public repo omit the token property and the preceding comma.

```json
{
  "repository": "OWNER/REPO",
  "site": "https://intellipartners.co.za",
  "token": "REPLACE_WITH_READ_ONLY_TOKEN"
}
```

**cPanel Terminal.** Check paths and parse the configuration without printing credentials:

```bash
chmod 600 "$HOME/.intellipartners-deploy" "$HOME/.intellipartners-releases/config.json"
source "$HOME/.intellipartners-deploy"
"$APP_PYTHON" --version
"$APP_PYTHON" -m json.tool "$HOME/.intellipartners-releases/config.json" >/dev/null
test -d "$WEB_ROOT" && test -s "$API_ROOT/.env" && echo "Site and API paths found"
bash -n "$HOME/bin/deploy-cpanel.sh"
```

## 5. Publish and verify the first release

1. On GitHub open **Actions → Check and release to cPanel → Run workflow**, choose **main**, and run it. Approve the production environment if prompted.
2. Check that **check** and **publish** both passed. Open **Releases**. The latest release should have a tag beginning with cpanel- and assets named release.zip and release.sha256. Keep the latest release slot for production bundles.
3. Run the first poll manually in **cPanel Terminal**:

```bash
source "$HOME/.intellipartners-deploy"
"$APP_PYTHON" "$HOME/bin/poll-release.py"
cat "$HOME/.intellipartners-releases/deployed"
curl -fsS https://intellipartners.co.za/api/health
```

4. Expect **Verified deployment** and a marker matching the GitHub release tag. The health JSON should contain ok=true and service=intellipartners-python-api. The poller also checks that the publicly served homepage matches the release index. Running the poller again for the same verified tag normally produces no output.
5. Open the homepage over HTTPS and run the invoice simulation. Submit one authorised test audit enquiry with a team-owned email address. Record its reference. Run the following in the same terminal. The drain command sends all due notifications, including the test job.

```bash
"$APP_PYTHON" "$API_ROOT/lead_jobs.py" drain
"$APP_PYTHON" "$API_ROOT/lead_jobs.py" report
```

Check the team inbox for that reference. In phpMyAdmin verify the matching audit_requests row and the notification's sent_at timestamp. This verifies database and SMTP delivery beyond the web health check.

## 6. Schedule releases and lead operations

In cPanel **Cron Jobs**, enter a monitored cron email address. Create the following jobs. Substitute the exact absolute interpreter and file paths from step 1. Enter the schedule in the five timing fields and only the command in the command field.

| Purpose | Schedule | Example command |
| --- | --- | --- |
| Poll for releases | `*/5 * * * *` | `/home/intelln5c4h2/virtualenv/api_backend/3.11/bin/python /home/intelln5c4h2/bin/poll-release.py` |
| Deliver queued notifications | `*/5 * * * *` | `/home/intelln5c4h2/virtualenv/api_backend/3.11/bin/python /home/intelln5c4h2/api_backend/lead_jobs.py drain` |
| Report queue and lead outcomes | `0 8 * * *` | `/home/intelln5c4h2/virtualenv/api_backend/3.11/bin/python /home/intelln5c4h2/api_backend/lead_jobs.py report` |

Keep one copy of each job. Times use the server timezone. The poller takes a lock to prevent concurrent installations. For each enquiry, an operator can record the first response with `lead_jobs.py mark IP-REFERENCE responded` using the app interpreter, then update the stage to qualified, booked or closed.

For hands-off publication after successful main pushes, set **Settings → Secrets and variables → Actions → Variables → New repository variable**, name AUTO_DEPLOY, value true. Environment approval rules still apply. A typical release becomes visible on the next five-minute poll plus installation and verification time. Leave AUTO_DEPLOY unset to retain manual publication.

## 7. Diagnose failures and roll back

| Symptom | First check |
| --- | --- |
| Publish job skipped | Use manual dispatch on main, or enable AUTO_DEPLOY for main pushes. Check environment approval. |
| GitHub 404 or 403 in cron output | Confirm the exact repository, a published latest release, token expiry, repository access and organisation approval. |
| Invalid checksum, missing asset or revision mismatch | Review both release assets and the tag. Publish a fresh tested bundle through Actions. |
| Dependency installation or restart failed | Check the configured interpreter, pip access, free disk space, application root and Passenger error log. |
| Health endpoint serves HTML | Check the /api application mount and both the root and Passenger rewrite directives. |
| Homepage verification fails | Check the domain document root, HTTPS redirects and caching or HTML rewriting. The check compares the served index with the built file. |
| Form records a lead but no email arrives | Run the report, inspect cron output and SMTP settings, then check cPanel Track Delivery. Retry an exhausted job with `lead_jobs.py retry IP-REFERENCE team` after fixing the cause. |

**Rollback.** Pause automatic publication while recovering. Restore a known-good production release as GitHub's latest release with both original assets, or revert the change on main and publish the tested revert. Run the poller manually and verify the marker, homepage, API and lead worker. The installer switches index.html last, but a mid-release failure can leave some new files live. The next poll retries an unverified release. If the site needs immediate recovery, disable the polling cron temporarily and use the site backup. Preserve newly captured leads. Database migrations and reversals require a separate reviewed procedure.

**After cutover.** Retire any previous SSH release automation and revoke its dedicated credentials after verifying the HTTPS route. Maintain a rotation reminder for the cPanel read token. Keep GitHub release approval, cPanel backups and cron failure email in place.

## Implementation references

- [GitHub Actions checks and publishing](.github/workflows/checks.yml)
- [Release poller](scripts/poll-release.py)
- [Hosting installation script](deploy-cpanel.sh)
- [Project and lead operations guide](README.md)
