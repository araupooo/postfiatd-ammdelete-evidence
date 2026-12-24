# Claim index — AMMDelete

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`.
Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`, misc detail
`src/xrpld/app/misc/detail/`, ledger `src/libxrpl/ledger/`.
AMMDelete.cpp/.h, Transactor.cpp/.h, InvariantCheck.cpp are
transactor-detail files unless pathed.

| Claim | Citation; harness case | Expected | Status |
|---|---|---|---|
| ttAMM_DELETE=40 delegatable, Asset/Asset2 required (A1) | transactions.macro:515-522; tx_format_type40_delegatable_required_assets | format | verified |
| mustDeleteAcct privilege (A1,A7) | transactions.macro:518; InvariantCheck.cpp:469-473; must_delete_acct_privilege_declared | privilege | verified |
| Non-universal flag (A1) | AMMDelete.h:33-53; Transactor.cpp:302-306; TxFlags.h:60-63; flags_non_universal_rejected | temINVALID_FLAG | verified |
| Universal flag bits pass (A1) | TxFlags.h:60-63; flags_universal_bits_ok | tesSUCCESS | verified |
| featureAMM off (A1) | transactions.macro:517; Transactor.h:419-420; feature_amm_off_disabled | temDISABLED | verified |
| fixUniversalNumber off, checkExtraFeatures (A1) | AMMDelete.cpp:30-34; AMMCore.cpp:128-132; fix_universal_number_off_disabled | temDISABLED | verified |
| Default base fee, no signers (A1) | Transactor.cpp:330-346; base_fee_default_no_signers | base | verified |
| Base fee plus per-signer (A1) | Transactor.cpp:340-345; base_fee_multisig_signers | 4x base | verified |
| ltAMM fields (A2) | ledger_entries.macro:391-402; ltamm_object_fields | object | verified |
| Keylet pair order-insensitive (A2) | Indexes.cpp:454-464; keylet_pair_order_insensitive | same key | verified |
| Distinct pair, distinct key (A2) | Indexes.cpp:454-464; keylet_distinct_pair_distinct_key | diff key | verified |
| Preflight same issue still success (A3) | AMMDelete.cpp:36-40; preflight_same_issue_still_success | tesSUCCESS | verified |
| Preflight XRP pair still success (A3) | AMMDelete.cpp:36-40; preflight_xrp_pair_still_success | tesSUCCESS | verified |
| No AMM for pair (A4) | AMMDelete.cpp:45-51; TER.h:227; preclaim_no_amm_ter_no_amm | terNO_AMM | verified |
| LP balance positive (A4) | AMMDelete.cpp:53-55; TER.h:333; preclaim_lp_positive_not_empty | tecAMM_NOT_EMPTY | verified |
| LP balance negative (A4) | AMMDelete.cpp:53-55; preclaim_lp_negative_not_empty | tecAMM_NOT_EMPTY | verified |
| LP balance zero (A4) | AMMDelete.cpp:53-57; preclaim_lp_zero_success | tesSUCCESS | verified |
| No sender check (A4) | AMMDelete.cpp:43-58; preclaim_no_sender_check | tesSUCCESS | verified |
| Same-issue pair finds no AMM (A3,A4) | AMMDelete.cpp:45-51; preclaim_same_issue_pair_no_amm | terNO_AMM | verified |
| Missing ltAMM at apply (A5) | AMMUtils.cpp:289-297; apply_missing_amm_object_internal_discarded | tecINTERNAL | verified |
| Missing root at apply (A5) | AMMUtils.cpp:299-308; apply_missing_root_internal_discarded | tecINTERNAL | verified |
| No trust lines, both erased (A5) | AMMUtils.cpp:315-337; apply_no_trustlines_erases_both | tesSUCCESS | verified |
| Few trust lines deleted (A5) | AMMUtils.cpp:310-337; apply_few_trustlines_success | tesSUCCESS | verified |
| 511 lines + ltAMM, one call (A5) | Protocol.h:289; View.cpp:3432-3433; apply_511_lines_plus_amm_one_call | tesSUCCESS | verified |
| 512 lines + ltAMM, incomplete then success (A5) | View.cpp:3432-3433; AMMDelete.cpp:69-70; apply_512_lines_plus_amm_incomplete_then_success | tecINCOMPLETE | verified |
| 600 lines, partial persists (A5) | AMMUtils.cpp:310-313; View.cpp:3432-3433; apply_600_lines_incomplete_partial_persist | tecINCOMPLETE | verified |
| Cap counts skipped ltAMM entry (A5) | AMMUtils.cpp:250-251; View.cpp:3432-3433; cap_counts_skipped_amm_entry | 511 deleted | verified |
| Incomplete applies sandbox, root remains (A5) | AMMDelete.cpp:67-72; incomplete_sandbox_applied_root_remains | applied | verified |
| Non-zero line balance (A5) | AMMUtils.cpp:263-272; nonzero_balance_line_internal_discarded | tecINTERNAL | verified |
| Non-trust-line owned entry (A5) | AMMUtils.cpp:253-261; non_trustline_owned_object_internal | tecINTERNAL | verified |
| dirRemove failure (A5) | AMMUtils.cpp:315-323; dir_remove_failure_internal_discarded | tecINTERNAL | verified |
| Empty-dir delete failure (A5) | AMMUtils.cpp:324-331; empty_dir_delete_failure_internal | tecINTERNAL | verified |
| Owner dir absent still erases (A5) | AMMUtils.cpp:324,333-336; owner_dir_absent_still_erases | tesSUCCESS | verified |
| Dangling directory entry (A5) | View.cpp:3436-3447; cleanup_dangling_dir_entry_tef_bad_ledger | tefBAD_LEDGER | verified |
| Repeat call after incomplete (A5) | AMMDelete.h:29-31; AMMDelete.cpp:53-57; repeat_call_after_incomplete_preclaim_still_passes | tesSUCCESS | verified |
| Trust line both sides AMM (A6) | View.cpp:3513-3518; trustline_both_sides_amm_internal | tecINTERNAL | verified |
| Trust line neither side AMM (A6) | View.cpp:3520-3522; trustline_neither_side_amm_ter_no_amm | terNO_AMM | verified |
| Trust line wrong target AMM (A6) | View.cpp:3524-3526; trustline_wrong_target_amm_ter_no_amm | terNO_AMM | verified |
| Trust line missing account (A6) | View.cpp:3508-3511; trustline_missing_account_internal | tecINTERNAL | verified |
| Trust line wrong entry type (A6) | View.cpp:3502-3503; trustline_not_ripple_state_internal | tecINTERNAL | verified |
| Reserve flag absent after delete (A6) | View.cpp:3528-3538; trustline_reserve_flag_absent_internal | tecINTERNAL | verified |
| Owner count, AMM low side (A6) | View.cpp:3536-3542; trustline_owner_count_non_amm_side_amm_low | -1 counterparty | verified |
| Owner count, AMM high side (A6) | View.cpp:3536-3542; trustline_owner_count_non_amm_side_amm_high | -1 counterparty | verified |
| trustDelete failure passthrough (A6) | View.cpp:1885-1923,3528-3534; trust_delete_failure_passthrough | tefBAD_LEDGER | verified |
| Invariant success, one root (A7) | InvariantCheck.cpp:473-476; invariant_success_exactly_one_root_ok | pass | verified |
| Invariant success, zero roots (A7) | InvariantCheck.cpp:478-484; invariant_success_zero_roots_fails | fail | verified |
| Invariant success, two roots (A7) | InvariantCheck.cpp:481-484; invariant_success_two_roots_fails | fail | verified |
| Invariant incomplete, zero roots (A7) | InvariantCheck.cpp:473,494-495; invariant_incomplete_zero_roots_ok | pass | verified |
| Invariant unprivileged root deletion (A7) | InvariantCheck.cpp:494-498; invariant_unprivileged_root_deletion_fails | fail | verified |
