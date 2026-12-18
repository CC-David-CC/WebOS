# Publish the 10,000,000 CC signup offer

A new person gets the trial grant on the offer they accept. Publishing a new offer leaves earlier balances and pending signups alone. The first four hours are included. With one guaranteed period, all 10,000,000 CC are available for services. A four-hour renewal still costs 200 CC. The recovery window stays at 24 hours. The Treasury supplies the grant from its existing balance.

## Rehearse the change

Check out the pinned `platform/accounts` and `platform/ledger` repositories. Use Python 3 with psycopg and local PostgreSQL 15 or later. Run as an ordinary user.

```sh
python3 -B scripts/test_signup_grant.py --pg-bin "$(pg_config --bindir)"
```

The test starts a temporary PostgreSQL cluster with a private local socket. It installs the earlier offers and verifies the new rules through the Ledger gateway. It checks stale registration forms, authority, repeat submissions, old and pending grants, the Treasury debit and renewal reserves.

## Deploy, then publish from Ledger

1. Verify the current parent, Accounts and Ledger service pins, both viewer roots and the public offer. Record the current periods, recovery days, grant and available Treasury balance. Verify the Ledger window can show the current and proposed grants. Back up the affected schemas and the gateway configuration. Retain the active edition and a tested recovery path.
2. Follow [the edition checklist](PUBLIC-APP-CACHE.md). Use the shared deployment lock and a quiet window. Install the pinned Ledger gateway module `webos_ledger/postgres.py` and verify its import and access controls. After Ledger 012 and Accounts 018, apply [Ledger 013](https://github.com/CC-David-CC/ledger-service/blob/webos/signup-10m/migrations/postgres/013_ten_million_signup.sql) and then [Accounts 019](https://github.com/CC-David-CC/accounts/blob/webos/signup-10m/migrations/postgres/019_ten_million_signup.sql) as migration owner. The migrations stage a proposal. They leave the published amount and wallets unchanged.
3. Check that the public offer still has its previous ID and amount and that `nextWelcome` is `10000000`. Verify the installed module, prior chat and app access, release manifest and edition.
4. As the signed-in Treasury operator, open **Apps**, **System Tools**, **Ledger** and the **Treasury** view. Review the introductory account terms. Keep one four-hour period and one recovery day. Choose **Review signup terms**. Confirm the proposed grant is 10,000,000 trial CC with the full amount available for services. Choose **Publish signup terms** once. If the reply is interrupted, check the current offer before trying again.
5. Open registration in a fresh browser. Check the amount, available service credits, renewal price and recovery window. A form open across the change has to refresh before registering. Verify a disposable signup receives a single posted grant with one matching movement from the Treasury. Repeating a sign-in must leave that grant unchanged. Reconcile any test charges and return unused trial credits through the normal retirement workflow.

## Recovery

Before publication, keep the current offer. Restore the preceding gateway and viewer pair under the lock if needed. Reinstall the previous `public_offer` and `publish_offer` definitions in one migration-owner transaction to withdraw the proposal. After publication, leave the current offer and its receipts intact during recovery. To revert the amount for future signups, restore the earlier proposal definitions and have the operator review and publish the prior amount as a new offer. Preserve both expanded constraints, the enrollment rows and the accepted offers. Never rewrite grant history or restore an older ledger over newer activity.
