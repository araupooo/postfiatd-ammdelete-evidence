# Postfiatd AMMDelete evidence pack

AMMDelete transactor rules at a pinned commit: transaction
format (type 40, mustDeleteAcct) and dual feature gate
(featureAMM and fixUniversalNumber), universal-only flags,
default base fee, ltAMM ledger object, unconditional
preflight, preclaim empty-AMM rule (zero LP-token balance
is the sole criterion), apply sandbox commit on success or
tecINCOMPLETE, 512-entry trust-line cleanup cap counting
the skipped ltAMM entry, per-line deletion with owner-count
release to the non-AMM side, root/ltAMM erasure, exactly-one
account-root invariant, and result codes.
Evidence: `evidence/2026-12-25-ammdelete/` (REPORT.md,
INDEX.md, harness/model.py, scripts/verify-upstream-pin.sh,
unedited logs, MANIFEST.sha256, clean-clone transcript
archived in repo; the clean-clone check also runs in
CI). CI: harness, upstream pin, manifest, tamper
detection, clean clone; separate tamper-abort
expected-failure workflow. `ci-evidence.md` at the
repository root archives the verification evidence for
this pack: harness result and digest, manifest and
tamper checks, and clean-clone evidence.
