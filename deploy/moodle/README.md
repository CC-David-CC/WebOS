# Moodle on the WebOS desktop

Sign in to WebOS and open **Apps → Education → Classes**, or visit **/moodle/login/index.php** and sign in with the same WebOS account. A remembered WebOS account can continue directly. Both routes use the same WebOS account service and single-use classroom ticket. The direct route can also resume a bookmarked Moodle page. The **Local Moodle login** link opens the separate Moodle account form. The app opens the classroom at **/moodle/**. The launcher uses the account's signed Files channel to issue a single-use ticket. The Moodle auth plugin redeems it on loopback and links the immutable WebOS subject to the Moodle account. Course creators receive permission in a named category. New classroom accounts receive ordinary authenticated-user privileges.

In WordCraft, save the working document in **My files**. In the Moodle assignment, choose **Add submission → Add file → WebOS My files**, select the document, save and submit. The repository plugin copies the selected revision into Moodle's assignment file area and records its WebOS subject, path, revision and SHA-256. To revise a submission, the instructor can allow another attempt. Each attempt keeps its own file. Moodle checks access when a grader or a student follows a file link.

## Service layout

The WebOS viewer build accepts `--moodle enabled`. Install `webos-rebuild-test.conf` as a dedicated systemd drop-in for the WebOS gateway. It sets `WEBOS_MOODLE=1` and loads `moodle-bridge-key` from the key used by Moodle. Keep this service configuration when switching viewer releases. The loopback bridge listens on port 23958. Serve only the Moodle release's `public` directory via `/srv/webos-moodle/www/moodle`. The PHP-FPM pool and Moodle cookie are dedicated to this app. Caddy routes the classroom path before the static viewer and excludes it from the two generic viewer CSP rules. Moodle's stored coursework is outside the document root.

Provision the classroom database in its own PostgreSQL 18 cluster on the private Unix socket under `/run/webos-moodle-db`, port 56358. Use separate system and PostgreSQL roles for the database owner process and the Moodle app. Set up the app schema with Moodle's native CLI installer. Run `webos/enable.php` after installation and enable the Moodle cron timer. Back up this database and its matching moodledata directory together. Existing WebOS accounts, chat, and Files services keep their own databases.

## Rehearsal

The December 6 three-account desktop rehearsal used the signed gateway on Surface16-1 and Moodle, PHP and PostgreSQL 18 on Naked Builder. A category-scoped instructor created WebOS Field Science, enrolled two students and published a rubric assignment and five-question quiz. The first and second submitted DOCX files carry revisions 1 and 2 of one WebOS item. The teacher reopened both. Student A received 8/10, 4/5 and a Natural course total of 12/15, then reopened the feedback in a fresh desktop session. Student B opened the assignment and Moodle denied the copied private submission and grade links.

## Direct login qualification

On December 6, 2026 the live classroom ran Moodle revision `7737978fdd179edaf8c23ebf8a3390a364573196`. A fresh Chromium session opened `/moodle/login/index.php`, received an error for invalid credentials, then signed in with a registered WebOS training account and reached My courses. After the classroom session cookie was cleared, a fresh tab continued with the remembered WebOS account and reopened the bookmarked monthly calendar. The same account opened Classes from the desktop. The explicit local Moodle login link displayed the native password form.

Run `tests/moodle_signin.py` with Playwright, `WEBOS_VIEWER_ORIGIN` and a private `MOODLE_QA_ACCOUNT_FILE` containing a training username and password. An existing Moodle installation can select the WebOS page through its native `alternateloginurl` setting. The WebOS bootstrap sets it for new installations. A running PHP service alone does not exercise the signed gateway handoff.
