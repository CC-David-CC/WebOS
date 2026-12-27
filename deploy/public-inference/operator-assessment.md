# Reviewing an unclassified inference receipt

Use a named database login with the webos_inference_assessor group role. The WebOS API login can read usage totals and cannot apply decisions. Only use this command for a specifically authorized case. Each decision is bound to the database login, original request, authenticated diagnostic, tariff, hold, policy, amount and reason. Keep personal data and prompt text out of the reason.

## Preview and apply

From scripts/webos_inference, preview one request with psql over the configured operator connection. Replace the example shell variables with the request UUID and a short authorization reference.

```sh
psql -X -v job="$request_id" -v policy=highest_input_v1 -v reason="$approval_reason" -f assess.psql
```

The preview is read-only. Review the counters, rate per 1,000 tokens, reservation, proposed CC and net amount returned. The highest_input_v1 rule retains all known rates, prices unknown input at the highest applicable input rate, and rounds up once per request. A waiver uses waive_v1 and costs zero. Neither changes the worker's classification. The standard charge uses the original tariff. The held amount and any lower client ceiling still apply.

To apply, use the returned digest and one new operation UUID. Retain both for a retry.

```sh
psql -X -v job="$request_id" -v policy=highest_input_v1 -v reason="$approval_reason" \
  -v digest="$preview_digest" -v operation="$operation_id" -f assess.psql
```

An identical retry returns the original amount. A changed preview, another settlement, conflicting observations, partial counts or a missing execution binding block a new posting. A signed diagnostic must be the only observation, cover a completed single execution, match the grant and output, and reconstruct the authenticated payload digest exactly. Authentication occurs when the service receives the observation. The operator procedure does not sign receipts or require worker keys.

Inspect webos_inference.assessed_usage for review_required. Later evidence stays on the order or in diagnostics, and requires independent review before a separate adjustment. Replaying a decision never posts an adjustment. Positive charges appear as “Operator assessment of inference usage” in Ledger. Waivers release the hold with no posting. Assessed goal and turn reports add assessments, assessed_cc, unknown, waivers and assessment_reviews. The ordinary response format is unchanged.

## Installation and qualification

This branch carries the metering module from the deployed 800K service and the assessment delta. The deployment target is the existing metered service with its current spending-limit and ledger migrations. Use only the changed module as an overlay on that service. Other files in this checkout may predate the live release.

1. Check the active schema, named constraints, roles and service hashes. Rehearse in disposable PostgreSQL with a synthetic funded actor. Install scripts/webos_inference/operator_assessment.sql once as the migration administrator. Grant SELECT on webos_inference.assessed_usage to the inference API login. The script creates a NOLOGIN assessor group. Grant it only to authorized operator logins.
2. Run tests/inference_assessment.py with TEST_INFERENCE_SERVICE, TEST_INFERENCE_ACCOUNTS and the service package on PYTHONPATH. Use a private fixture administrator with permission to create the assessment_denied role before testing and the assessment_named role during the test. Never run the test against a live database. Run inference_waived_goal.py, inference_public_billing_policy.psql and inference_metered_ledger_audit.psql. The two rejected fixtures deliberately retain their holds. The older inference_meter.psql requires the pre-policy fixture with a 10,000 CC account.
3. Under the fleet deployment locks, check for running requests, apply the migration and view grant, then switch only metering.py. Check the loaded hash, listener health, normal reads and role permissions before invoking the command. Run the ledger audit after settlement and check the original diagnostic and hold.

## Three-stage worker

The R730 patch targets the structured worker bootstrap.cpp with SHA-256 ecedbba6e90acc794da7dfd54fa839c5b23fc46c8e831067eb337ee8bf81c86a. Apply r730-staged-source.patch with patch -p1 in an isolated copy of that build and put parked_source.hpp beside bootstrap.cpp. Compile tests/parked_source.cpp as C++20 with the engine include directory and this directory on the include path. A successful staged restore qualifies for the RAM rate only when every stage has untagged KV and no pending copy. Ambiguous sources remain unknown. The disk and resident paths are unchanged. Test a real parked restore on the three GPUs before enabling this binary. Historical assessments stay independent of the new classifier.
