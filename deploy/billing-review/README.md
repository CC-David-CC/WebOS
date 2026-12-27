# Account Management billing review

The signed gateway derives the payer or reviewer from the current WebOS session. The browser supplies a bill number and action, never a payer or destination wallet. The only amount a reviewer can enter is a partial refund in whole CC. Install the PostgreSQL assessment migration first. Apply `scripts/billing_review.sql`, then `scripts/partial_refunds.sql` as the migration owner. On existing Billing Review installations apply only the second migration. Publish the matching Ledger and Account Management apps and `scripts/run_development.py` gateway together. The schema scripts are one-time migrations. The gateway service receives execute permission on the checked entry point only.

## Scope

* Billing shows the signed-in payer's ledger holds, including posted and released entries. Sponsored charges are shown to their ledger payer. This version does not delegate personal disputes to company officers.
* Billing review initially grants administrators `billing.review`. The database verifies role, account generation, active session and expiry on every request. A reviewer cannot decide their own personal bill or a workspace bill where they are the current owner. Assign a second independent reviewer if necessary.
* Service categories are inference, compute, checkpoint transfer, mail, business opening and account renewal. Unrecognized hold references remain visible under Other. Grants and peer transfers are excluded.
* An inference assessment needs a completed request with verified single-leg diagnostics. Unknown input is priced at the highest original input tariff or the whole charge is waived. Other holds require their original service to finish or reconcile them. No age rule automatically settles anything.
* Customers can dispute a posted charge once. Reviewers can uphold an open dispute. A reviewer who is also a Treasury operator can issue one or more refunds against a posted charge. A partial refund resolves a pending dispute. The remaining balance stays eligible for additional refunds. An upheld decision closes the case.
* Enter a positive whole number below the net charge for a partial refund. The server recomputes the amount and wallet split on confirmation. For example, refunds of 200 and 150 against 1,000 CC leave 650 CC. Refund remaining balance returns exactly 650. The legacy full reversal and later partial refunds are mutually exclusive.
* The original allocation spends trial credits first. Refunds restore regular credits first up to their contribution, then trial credits. With 700 trial and 300 regular CC used, a refund of 350 restores 300 regular and 50 trial CC. The deferred ledger checks reject any excess to either wallet. An incremental refund has kind `refund`, a unique operation reference and the original reference in `related`. The decision records the posting number. Full reversals of untouched charges retain kind `reversal`.
* A decision preview binds the actor, original bill, dispute, operation UUID, reason and quoted values. Confirmation rechecks eligibility and records the signed-in subject and username alongside the decision in one transaction. Replaying the same confirmation is safe. The underlying meter records the database session role. Older CLI entries retain their original database attribution. Customer views omit internal names and older private justifications.
* Ledger shows the original posting and the offset separately. Historical usage counters remain unchanged. Subtract linked refunds or the full reversal when computing net spend. Report each movement in its posting period.

## Local reminders

Apply `alerts.sql` to the same database. Create the noninteractive system user `webos_billing_alert` for local PostgreSQL peer authentication. Install alerts.py at /opt/webos-billing-review/alerts.py and both units under /etc/systemd/system. Set ALERT_RECIPIENT in a root-owned /etc/webos-billing-review.env to the verified operator mailbox. Reload systemd and enable webos-billing-review.timer. The mail host must accept local delivery from loopback. The timer runs every five minutes. It checks reservations at least 30 minutes old, open disputes and late evidence without a refund. Email includes counts only. Unchanged queues get daily reminders, changed queues at most hourly while nonempty. A clear queue resets suppression. Delivery failures retry on the next check. Check the service journal for submission status.

## Verification

Run `python3 deploy/billing-review/test_alerts.py` and the app's Chromium tests. BROWSER_BIN can select a local Chromium installation. Use UTC for the existing sponsorship date fixture.

Use a disposable PostgreSQL 16 cluster with a schema-only deployment, synthetic sessions and wallets and the tariff tables. Load the fixture in this directory before the two migrations. Use the deployed webos_inference Python package, TEST_INFERENCE_SERVICE=billingtest pointing to this disposable database and TEST_INFERENCE_ACCOUNTS=meterqa. Combine the helper definitions through fixture() in tests/inference_assessment.py with tests/billing_review.py. The test exercises all six categories, stale confirmation, duplicate delivery, cross-account and role restrictions, disputes, reversals, waiver and assessment. Do not run the fixture against a real ledger.


## Refund regression

Run the two billing migrations and alerts.sql in the disposable fixture above. Append tests/partial_refunds.py to the combined Python test and run it in that cluster. This covers stale and simultaneous requests, partial refunds across all six services, replay, original wallet caps, final balances, period statements and interoperation with the older reversal workflow.

For Chromium point tests/refund_browser.py at a command that starts a fresh pg_virtualenv PostgreSQL 16 regression cluster, sets PGDATABASE=postgres, loads the same schema, roles, fixture and migrations and runs tests/refund_fixture.py with psycopg on stdin and stdout. The browser uses the real app modules against the disposable database. No live account or email is needed.
