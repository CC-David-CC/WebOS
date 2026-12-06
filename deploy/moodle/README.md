# Moodle on the WebOS desktop

Sign in to WebOS and open **Apps → Education → Moodle**. The app opens the classroom at **/moodle/**. The launcher uses the account's signed Files channel to issue a single-use ticket. The Moodle auth plugin redeems it on loopback and links the immutable WebOS subject to the Moodle account. Course creators receive permission in a named category. New classroom accounts receive ordinary authenticated-user privileges.

In WordCraft, save the working document in **My files**. In the Moodle assignment, choose **Add submission → Add file → WebOS My files**, select the document, save and submit. The repository plugin copies the selected revision into Moodle's assignment file area and records its WebOS subject, path, revision and SHA-256. To revise a submission, the instructor can allow another attempt. Each attempt keeps its own file. Moodle checks access when a grader or a student follows a file link.

## Service layout

The WebOS viewer build accepts `--moodle enabled`. Set `WEBOS_MOODLE=1` and load the gateway credential `moodle-bridge-key` from the same key used by Moodle. The loopback bridge listens on port 23958. Serve only the Moodle release's `public` directory via `/srv/webos-moodle/www/moodle`. The PHP-FPM pool and Moodle cookie are dedicated to this app. Caddy routes the classroom path before the static viewer and excludes it from the two generic viewer CSP rules. Moodle's stored coursework is outside the document root.

Provision the classroom database in its own PostgreSQL 18 cluster on the private Unix socket under `/run/webos-moodle-db`, port 56358. Use separate system and PostgreSQL roles for the database owner process and the Moodle app. Set up the app schema with Moodle's native CLI installer. Run `webos/enable.php` after installation and enable the Moodle cron timer. Back up this database and its matching moodledata directory together. Existing WebOS accounts, chat, and Files services keep their own databases.

## Rehearsal

The December 6 three-account desktop rehearsal used the signed gateway on Surface16-1 and Moodle, PHP and PostgreSQL 18 on Naked Builder. A category-scoped instructor created WebOS Field Science, enrolled two students and published a rubric assignment and five-question quiz. The first and second submitted DOCX files carry revisions 1 and 2 of one WebOS item. The teacher reopened both. Student A received 8/10, 4/5 and a Natural course total of 12/15, then reopened the feedback in a fresh desktop session. Student B opened the assignment and Moodle denied the copied private submission and grade links.
