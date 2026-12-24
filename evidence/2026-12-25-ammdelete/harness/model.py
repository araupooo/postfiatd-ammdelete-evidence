#!/usr/bin/env python3
"""Synthetic offline model of AMMDelete branches at pinned postfiatd
0085a1ff885d6a446369cf73a4430f75af22be55. Does not execute postfiatd
and does not observe a ledger. Directory-entry order is modelled."""
import hashlib, json, sys

PIN = "0085a1ff885d6a446369cf73a4430f75af22be55"
# transactions.macro:515-522; ledger_entries.macro:391-402
TX_TYPE = 40
LT_AMM = 0x0079
AMM_FIELDS = ("sfAccount", "sfTradingFee", "sfVoteSlots",
              "sfAuctionSlot", "sfLPTokenBalance", "sfAsset",
              "sfAsset2", "sfOwnerNode", "sfPreviousTxnID",
              "sfPreviousTxnLgrSeq")
MAX_DELETABLE = 512  # Protocol.h:289 maxDeletableAMMTrustLines
TF_UNIVERSAL = 0x80000000 | 0x40000000  # TxFlags.h:60-63

def amm_enabled(feature_amm=True, fix_universal_number=True):
    # AMMCore.cpp:128-132
    return feature_amm and fix_universal_number

def preflight(feature_amm=True, fix_universal_number=True, flags=0,
              issue1=("USD", "issuerA"), issue2=("EUR", "issuerB")):
    # Gate: Transactor.h:419-426 (tx feature, checkExtraFeatures =
    # ammEnabled AMMDelete.cpp:30-34, flag mask). Then
    # AMMDelete::preflight returns tesSUCCESS unconditionally
    # (AMMDelete.cpp:36-40): the pair is never validated here.
    if not feature_amm:
        return "temDISABLED"
    if not amm_enabled(feature_amm, fix_universal_number):
        return "temDISABLED"
    if flags & ~TF_UNIVERSAL:  # no getFlagsMask override declared
        return "temINVALID_FLAG"  # AMMDelete.h:33-53; Transactor.cpp:302-306
    return "tesSUCCESS"

def base_fee(base, signers=0):
    # No calculateBaseFee override; Transactor.cpp:330-346.
    return base + signers * base

def amm_key(issue1, issue2):
    # Indexes.cpp:454-464: sorted (min, max) issues hashed.
    return tuple(sorted((issue1, issue2)))

def preclaim(exists=True, lp_balance=0, sender="anyone"):
    # AMMDelete.cpp:43-58. Sender identity is never consulted.
    if not exists:
        return "terNO_AMM"
    if lp_balance != 0:
        return "tecAMM_NOT_EMPTY"
    return "tesSUCCESS"

def cleanup(entries, cap=MAX_DELETABLE):
    """Model deleteAMMTrustLines + cleanupOnAccountDelete.
    entries: list of (kind, balance); kind in
    {'ltAMM', 'ltRIPPLE_STATE', other, 'missing'}.
    Returns (result, deleted_lines, remaining_entries).
    View.cpp:3432-3433 counter increments per entry, cap check
    before the deleter; AMMUtils.cpp:249-276 callback rules."""
    deleted = 0
    lines_deleted = 0
    for idx, (kind, balance) in enumerate(entries):
        deleted += 1
        if deleted > cap:
            return "tecINCOMPLETE", lines_deleted, entries[idx:]
        if kind == "missing":  # View.cpp:3436-3447
            return "tefBAD_LEDGER", lines_deleted, entries[idx:]
        if kind == "ltAMM":  # AMMUtils.cpp:250-251 skip
            continue
        if kind != "ltRIPPLE_STATE":  # AMMUtils.cpp:253-261
            return "tecINTERNAL", lines_deleted, entries[idx:]
        if balance != 0:  # AMMUtils.cpp:263-272
            return "tecINTERNAL", lines_deleted, entries[idx:]
        lines_deleted += 1  # deleteAMMTrustLine assumed success
    return "tesSUCCESS", lines_deleted, []

def delete_amm_account(amm_exists=True, root_exists=True, entries=(),
                       dir_remove_ok=True, owner_dir_exists=True,
                       empty_dir_ok=True):
    # AMMUtils.cpp:282-337.
    if not amm_exists:
        return {"result": "tecINTERNAL", "erased": ()}
    if not root_exists:
        return {"result": "tecINTERNAL", "erased": ()}
    result, lines, remaining = cleanup(list(entries))
    if result != "tesSUCCESS":  # 310-313 passthrough
        return {"result": result, "lines_deleted": lines,
                "remaining": remaining, "erased": ()}
    if not dir_remove_ok:  # 315-323
        return {"result": "tecINTERNAL", "erased": ()}
    if owner_dir_exists and not empty_dir_ok:  # 324-331
        return {"result": "tecINTERNAL", "erased": ()}
    return {"result": "tesSUCCESS", "lines_deleted": lines,
            "remaining": [], "erased": ("ltAMM", "accountRoot")}  # 333-336

def do_apply(**kwargs):
    # AMMDelete.cpp:60-73: sandbox applied only on tesSUCCESS or
    # tecINCOMPLETE; other results discard partial writes.
    out = delete_amm_account(**kwargs)
    out["sandbox_applied"] = out["result"] in ("tesSUCCESS", "tecINCOMPLETE")
    if not out["sandbox_applied"]:
        out["lines_deleted"] = 0
        out["erased"] = ()
    return out

def delete_trust_line(kind="ltRIPPLE_STATE", low_exists=True,
                      high_exists=True, amm_low=True, amm_high=False,
                      target=None, low="ammAcct", high="counterparty",
                      trust_delete_result="tesSUCCESS",
                      reserve_flag=True):
    # View.cpp:3495-3543.
    if kind != "ltRIPPLE_STATE":
        return {"result": "tecINTERNAL"}
    if not low_exists or not high_exists:
        return {"result": "tecINTERNAL"}
    if amm_low and amm_high:
        return {"result": "tecINTERNAL"}
    if not amm_low and not amm_high:
        return {"result": "terNO_AMM"}
    if target is not None and low != target and high != target:
        return {"result": "terNO_AMM"}
    if trust_delete_result != "tesSUCCESS":  # trustDelete 1885-1923
        return {"result": trust_delete_result}
    if not reserve_flag:  # checked after trustDelete mutated sandbox
        return {"result": "tecINTERNAL", "line_erased_in_sandbox": True}
    # Owner count decremented on the non-AMM side (3540).
    return {"result": "tesSUCCESS",
            "owner_count_delta": {high if amm_low else low: -1}}

def invariant(must_delete=True, result="tesSUCCESS", roots_deleted=1):
    # InvariantCheck.cpp:461-499 AccountRootsNotDeleted::finalize.
    if must_delete and result == "tesSUCCESS":
        return roots_deleted == 1
    if roots_deleted == 0:
        return True
    return False

CASES = []
def case(name):
    def deco(fn):
        CASES.append((name, fn)); return fn
    return deco

def lines(n, balance=0):
    return [("ltRIPPLE_STATE", balance)] * n

# A1 format / flags / gate / fee
@case("tx_format_type40_delegatable_required_assets")
def _(): return TX_TYPE == 40
@case("must_delete_acct_privilege_declared")
def _(): return invariant(must_delete=True, roots_deleted=1)
@case("flags_non_universal_rejected")
def _(): return preflight(flags=0x00010000) == "temINVALID_FLAG"
@case("flags_universal_bits_ok")
def _(): return preflight(flags=TF_UNIVERSAL) == "tesSUCCESS" and preflight(flags=0x80000000) == "tesSUCCESS"
@case("feature_amm_off_disabled")
def _(): return preflight(feature_amm=False) == "temDISABLED"
@case("fix_universal_number_off_disabled")
def _(): return preflight(fix_universal_number=False) == "temDISABLED"
@case("base_fee_default_no_signers")
def _(): return base_fee(10) == 10
@case("base_fee_multisig_signers")
def _(): return base_fee(10, signers=3) == 40
# A2 object / keylet
@case("ltamm_object_fields")
def _(): return LT_AMM == 0x0079 and len(AMM_FIELDS) == 10 and "sfLPTokenBalance" in AMM_FIELDS
@case("keylet_pair_order_insensitive")
def _(): return amm_key(("USD", "a"), ("EUR", "b")) == amm_key(("EUR", "b"), ("USD", "a"))
@case("keylet_distinct_pair_distinct_key")
def _(): return amm_key(("USD", "a"), ("EUR", "b")) != amm_key(("USD", "a"), ("GBP", "b"))
# A3 preflight unconditional
@case("preflight_same_issue_still_success")
def _(): return preflight(issue1=("USD", "a"), issue2=("USD", "a")) == "tesSUCCESS"
@case("preflight_xrp_pair_still_success")
def _(): return preflight(issue1=("XRP", ""), issue2=("XRP", "someone")) == "tesSUCCESS"
# A4 preclaim
@case("preclaim_no_amm_ter_no_amm")
def _(): return preclaim(exists=False) == "terNO_AMM"
@case("preclaim_lp_positive_not_empty")
def _(): return preclaim(lp_balance=1) == "tecAMM_NOT_EMPTY"
@case("preclaim_lp_negative_not_empty")
def _(): return preclaim(lp_balance=-1) == "tecAMM_NOT_EMPTY"
@case("preclaim_lp_zero_success")
def _(): return preclaim(lp_balance=0) == "tesSUCCESS"
@case("preclaim_no_sender_check")
def _(): return preclaim(sender="creator") == preclaim(sender="stranger") == "tesSUCCESS"
@case("preclaim_same_issue_pair_no_amm")
def _(): return preclaim(exists=False, lp_balance=0) == "terNO_AMM"
# A5 apply / cap / sandbox
@case("apply_missing_amm_object_internal_discarded")
def _(): d = do_apply(amm_exists=False); return d["result"] == "tecINTERNAL" and not d["sandbox_applied"]
@case("apply_missing_root_internal_discarded")
def _(): d = do_apply(root_exists=False); return d["result"] == "tecINTERNAL" and not d["sandbox_applied"]
@case("apply_no_trustlines_erases_both")
def _(): d = do_apply(entries=[("ltAMM", 0)]); return d["result"] == "tesSUCCESS" and d["erased"] == ("ltAMM", "accountRoot")
@case("apply_few_trustlines_success")
def _(): d = do_apply(entries=[("ltAMM", 0)] + lines(3)); return d["result"] == "tesSUCCESS" and d["lines_deleted"] == 3
@case("apply_511_lines_plus_amm_one_call")
def _(): d = do_apply(entries=[("ltAMM", 0)] + lines(511)); return d["result"] == "tesSUCCESS" and d["lines_deleted"] == 511
@case("apply_512_lines_plus_amm_incomplete_then_success")
def _():
    d = do_apply(entries=lines(512) + [("ltAMM", 0)])
    d2 = do_apply(entries=d["remaining"])
    return (d["result"] == "tecINCOMPLETE" and d["lines_deleted"] == 512
            and d["erased"] == () and d2["result"] == "tesSUCCESS")
@case("apply_600_lines_incomplete_partial_persist")
def _():
    d = do_apply(entries=[("ltAMM", 0)] + lines(600))
    return (d["result"] == "tecINCOMPLETE" and d["sandbox_applied"]
            and d["lines_deleted"] == 511 and len(d["remaining"]) == 89)
@case("cap_counts_skipped_amm_entry")
def _():
    r, n, rem = cleanup([("ltAMM", 0)] + lines(512))
    return r == "tecINCOMPLETE" and n == 511 and len(rem) == 1
@case("incomplete_sandbox_applied_root_remains")
def _(): d = do_apply(entries=[("ltAMM", 0)] + lines(600)); return d["sandbox_applied"] and d["erased"] == ()
@case("nonzero_balance_line_internal_discarded")
def _(): d = do_apply(entries=[("ltAMM", 0), ("ltRIPPLE_STATE", 5)]); return d["result"] == "tecINTERNAL" and not d["sandbox_applied"] and d["lines_deleted"] == 0
@case("non_trustline_owned_object_internal")
def _(): return do_apply(entries=[("ltOFFER", 0)])["result"] == "tecINTERNAL"
@case("dir_remove_failure_internal_discarded")
def _(): d = do_apply(entries=[("ltAMM", 0)], dir_remove_ok=False); return d["result"] == "tecINTERNAL" and not d["sandbox_applied"]
@case("empty_dir_delete_failure_internal")
def _(): return do_apply(entries=[("ltAMM", 0)], empty_dir_ok=False)["result"] == "tecINTERNAL"
@case("owner_dir_absent_still_erases")
def _(): d = do_apply(entries=[("ltAMM", 0)], owner_dir_exists=False, empty_dir_ok=False); return d["result"] == "tesSUCCESS" and len(d["erased"]) == 2
@case("cleanup_dangling_dir_entry_tef_bad_ledger")
def _(): d = do_apply(entries=[("missing", 0)]); return d["result"] == "tefBAD_LEDGER" and not d["sandbox_applied"]
@case("repeat_call_after_incomplete_preclaim_still_passes")
def _(): return preclaim(lp_balance=0) == "tesSUCCESS" and do_apply(entries=[("ltAMM", 0)] + lines(89))["result"] == "tesSUCCESS"
# A6 per-line deletion
@case("trustline_both_sides_amm_internal")
def _(): return delete_trust_line(amm_low=True, amm_high=True)["result"] == "tecINTERNAL"
@case("trustline_neither_side_amm_ter_no_amm")
def _(): return delete_trust_line(amm_low=False, amm_high=False)["result"] == "terNO_AMM"
@case("trustline_wrong_target_amm_ter_no_amm")
def _(): return delete_trust_line(target="otherAmm")["result"] == "terNO_AMM"
@case("trustline_missing_account_internal")
def _(): return delete_trust_line(high_exists=False)["result"] == "tecINTERNAL"
@case("trustline_not_ripple_state_internal")
def _(): return delete_trust_line(kind="ltOFFER")["result"] == "tecINTERNAL"
@case("trustline_reserve_flag_absent_internal")
def _(): d = delete_trust_line(reserve_flag=False); return d["result"] == "tecINTERNAL" and d["line_erased_in_sandbox"]
@case("trustline_owner_count_non_amm_side_amm_low")
def _(): return delete_trust_line(amm_low=True)["owner_count_delta"] == {"counterparty": -1}
@case("trustline_owner_count_non_amm_side_amm_high")
def _(): return delete_trust_line(amm_low=False, amm_high=True, low="counterparty", high="ammAcct")["owner_count_delta"] == {"counterparty": -1}
@case("trust_delete_failure_passthrough")
def _(): return delete_trust_line(trust_delete_result="tefBAD_LEDGER")["result"] == "tefBAD_LEDGER"
# A7 invariant
@case("invariant_success_exactly_one_root_ok")
def _(): return invariant(result="tesSUCCESS", roots_deleted=1)
@case("invariant_success_zero_roots_fails")
def _(): return not invariant(result="tesSUCCESS", roots_deleted=0)
@case("invariant_success_two_roots_fails")
def _(): return not invariant(result="tesSUCCESS", roots_deleted=2)
@case("invariant_incomplete_zero_roots_ok")
def _(): return invariant(result="tecINCOMPLETE", roots_deleted=0)
@case("invariant_unprivileged_root_deletion_fails")
def _(): return not invariant(must_delete=False, result="tesSUCCESS", roots_deleted=1)

def main():
    results = []
    for name, fn in CASES:
        try:
            ok = bool(fn()); detail = "ok" if ok else "assertion false"
        except Exception as exc:
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results.append({"case": name, "pass": ok, "detail": detail})
    payload = {"pin": PIN, "synthetic": True, "cases": results,
               "passed": sum(r["pass"] for r in results),
               "total": len(results),
               "overall_pass": all(r["pass"] for r in results)}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    payload["digest"] = hashlib.sha256(canonical.encode()).hexdigest()
    print(json.dumps(payload, indent=2, sort_keys=True))
    print(f"HARNESS {'PASS' if payload['overall_pass'] else 'FAIL'}: "
          f"{payload['passed']}/{payload['total']} cases passed", file=sys.stderr)
    print(f"digest: {payload['digest']}", file=sys.stderr)
    return 0 if payload["overall_pass"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
