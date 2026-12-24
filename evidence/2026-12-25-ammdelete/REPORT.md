# Postfiatd AMMDelete evidence pack

Pinned postfiatd `0085a1ff885d6a446369cf73a4430f75af22be55`. [FAKTA] Every source claim below
was read at that commit in a local checkout and cited by
file and line. [ANALISIS] The harness is a synthetic branch
model of those citations; it does not execute postfiatd.
[ESTIMASI] No live-network quantities are estimated.

Paths: transactors `src/xrpld/app/tx/detail/`, protocol
`include/xrpl/protocol/`, ledger `src/libxrpl/ledger/`,
misc `src/xrpld/app/misc/`. AMMDelete.cpp/.h and
Transactor.cpp/.h are transactor-detail files unless pathed.
AMMUtils.cpp is `src/xrpld/app/misc/detail/AMMUtils.cpp`;
View.cpp is `src/libxrpl/ledger/View.cpp`.

## A1. Transactor, format, flags, feature gate, fee

[FAKTA] `ttAMM_DELETE` is transaction type 40, delegatable,
gated on `featureAMM`, marked `mustDeleteAcct`, with only
`sfAsset` and `sfAsset2`, both required
(`include/xrpl/protocol/detail/transactions.macro:511-522`).
The header states the purpose: delete an AMM in the empty
state (zero LP tokens), deleting trust lines up to a
configured maximum; if all are deleted the ltAMM object
and root account are deleted, otherwise AMMDelete should
be called again (`AMMDelete.h:27-32`). The class derives
from `Transactor`, uses a `Normal` consequences factory,
and declares only `checkExtraFeatures`, `preflight`,
`preclaim`, and `doApply` (`AMMDelete.h:33-53`) — no
`getFlagsMask` and no `calculateBaseFee` override.
[FAKTA] The generic gate runs first: `invokePreflight`
returns `temDISABLED` when the transaction type's feature
is not enabled, then when `checkExtraFeatures` fails, then
flag-mask preflight, then `T::preflight`
(`Transactor.h:410-435`).
`AMMDelete::checkExtraFeatures` requires `ammEnabled`
(`AMMDelete.cpp:30-34`), which is `featureAMM` AND
`fixUniversalNumber` (`src/libxrpl/protocol/AMMCore.cpp:128-132`).
[ANALISIS] AMMDelete therefore needs both amendments; the
macro gate alone is not sufficient. Both are declared
supported, default-yes
(`include/xrpl/protocol/detail/features.macro:85,90`); that
declaration alone does not establish enablement on any
live network.
[FAKTA] There are no AMMDelete-specific flags, so the base
`Transactor::getFlagsMask` returning `tfUniversalMask`
applies (`Transactor.cpp:302-306`); the universal bits are
`tfFullyCanonicalSig` (0x80000000) and `tfInnerBatchTxn`
(0x40000000), and the mask is their complement
(`include/xrpl/protocol/TxFlags.h:60-63`). Any other flag
bit is `temINVALID_FLAG` (declared `TER.h:111`;
`temDISABLED` at `TER.h:114`).
[FAKTA] With no fee override, the default base fee applies:
`fees().base` plus one further base fee per multisignature
signer (`Transactor.cpp:330-346`). Unlike pool creation,
deletion does not charge an owner-reserve increment.
[FAKTA] Field numbers: `sfAsset` ISSUE field 3, `sfAsset2`
ISSUE field 4, `sfLPTokenBalance` AMOUNT field 31,
`sfAMMID` UINT256 field 14, `sfOwnerNode` UINT64 field 4
(`include/xrpl/protocol/detail/sfields.macro:142,198,286,368-369`).

## A2. The object being deleted, and how it is named

[FAKTA] The pool object is `ltAMM` (0x0079) with required
`sfAccount`, `sfLPTokenBalance`, `sfAsset`, `sfAsset2`,
`sfOwnerNode`; default `sfTradingFee`; optional
`sfVoteSlots`, `sfAuctionSlot`, `sfPreviousTxnID`,
`sfPreviousTxnLgrSeq`
(`include/xrpl/protocol/detail/ledger_entries.macro:391-402`).
[FAKTA] Its keylet hashes the AMM namespace with the two
issues in sorted (min, max) order, account then currency
for each (`src/libxrpl/protocol/Indexes.cpp:454-464`), so
(sfAsset, sfAsset2) and the swapped pair name the same
object in both preclaim and apply.
[ANALISIS] A caller therefore cannot delete a different
pool by swapping the fields, and there is no field naming
the pool account directly: the account is reached only
through the ltAMM object's `sfAccount` (A4).

## A3. Preflight: unconditional success

[FAKTA] `AMMDelete::preflight` ignores its context and
returns `tesSUCCESS` unconditionally (`AMMDelete.cpp:36-40`).
[ANALISIS] There is no preflight validation of the asset
pair at all: identical issues, an XRP/XRP pair, or a
nonsense issuer all pass preflight and are resolved only
by the preclaim keylet lookup (A4), which finds no ltAMM
for such a pair and returns `terNO_AMM`. Malformed-class
rejection for this type comes only from the generic gate
and flag mask (A1) and from generic format/signature
preflight, not from the transactor itself.

## A4. Preclaim: empty-AMM rule

[FAKTA] Preclaim reads the ltAMM object for the pair; if
none exists it returns retryable `terNO_AMM`
(`AMMDelete.cpp:45-51`; declared `TER.h:227`, "AMM doesn't
exist for the asset pair"). It then reads
`sfLPTokenBalance` and returns `tecAMM_NOT_EMPTY` (code
167, `TER.h:333`) whenever that balance is not exactly
zero (`AMMDelete.cpp:53-55`). Otherwise it returns
`tesSUCCESS` (`AMMDelete.cpp:57`).
[ANALISIS] Zero LP-token balance is the sole emptiness
criterion at preclaim: pool-asset balances, trust-line
balances, vote/auction slots, and the sender's identity
are not checked. A positive or a negative LP balance both
fail, since the test is inequality with zero. Any account
may submit the deletion of an empty pool; nothing ties
the sender to the pool creator or to an LP holder, so
cleanup is permissionless and the sender pays the fee.
[ANALISIS] The flip side appears in apply (A5): an empty
pool whose trust lines still carry non-zero balances
passes preclaim but fails inside cleanup, so preclaim
success does not guarantee the pool is deletable.

## A5. Apply: sandbox, trust-line cleanup cap, erasure

[FAKTA] `doApply` works in a `Sandbox`, calls
`deleteAMMAccount` with the two issues, and applies the
sandbox to the raw view only when the result is
`tesSUCCESS` or `tecINCOMPLETE`; any other result discards
the partial writes (`AMMDelete.cpp:60-73`).
[FAKTA] `deleteAMMAccount` peeks the ltAMM object and then
the root account named by its `sfAccount`; either missing
is `tecINTERNAL` (code 144, `TER.h:310`), both marked
coverage-excluded unreachable paths
(`AMMUtils.cpp:282-308`; declared
`src/xrpld/app/misc/AMMUtils.h:97-105`).
[FAKTA] It then deletes the AMM account's trust lines via
`deleteAMMTrustLines` with cap `maxDeletableAMMTrustLines`
= 512 (`AMMUtils.cpp:310-313`;
`include/xrpl/protocol/Protocol.h:286-289`), and returns
that result unchanged on any non-success
(`AMMUtils.cpp:310-313`).
[FAKTA] The cleanup callback skips the ltAMM entry itself
(`SkipEntry::Yes`), rejects any owned entry that is not a
trust line (`ltRIPPLE_STATE`) with `tecINTERNAL`, rejects
a trust line with non-zero `sfBalance` with `tecINTERNAL`,
and otherwise delegates to `deleteAMMTrustLine`
(`AMMUtils.cpp:236-280`).
[FAKTA] The generic walker `cleanupOnAccountDelete`
increments its counter for every owner-directory entry
before invoking the deleter and returns `tecINCOMPLETE`
(code 169, `TER.h:335`) as soon as the count exceeds the
cap, before processing that entry; a directory entry
pointing at a missing object is `tefBAD_LEDGER`
(`View.cpp:3413-3493`; contract at
`include/xrpl/ledger/View.h:1126-1139`).
[ANALISIS] Because the skipped ltAMM entry also consumes
counter budget, one call processes at most 512 directory
entries, not necessarily 512 trust lines: with the ltAMM
entry among the first 512, at most 511 trust lines are
deleted in that call. A pool with exactly 512 trust lines
plus its ltAMM entry returns `tecINCOMPLETE` on the first
call even though only the ltAMM entry remains unprocessed,
and a second call finishes the deletion.
[ANALISIS] `tecINCOMPLETE` is a committed partial result,
not a failure rollback: doApply applies the sandbox, so
the trust lines deleted so far stay deleted, while the
ltAMM object and root account remain and preclaim still
passes (LP balance still zero), so the caller simply
repeats AMMDelete until `tesSUCCESS`, exactly as the
header describes (`AMMDelete.h:29-31`). By contrast a
`tecINTERNAL`/`tefBAD_LEDGER` result discards the whole
sandbox, so a non-zero-balance trust line or a foreign
owned object blocks deletion repeatably with no partial
progress (A4).
[FAKTA] Once cleanup succeeds, the ltAMM entry is removed
from the AMM account's owner directory via `dirRemove`
using `sfOwnerNode`; failure is `tecINTERNAL`. If the
owner directory still exists it must then delete as an
empty directory, else `tecINTERNAL`. Finally both the
ltAMM object and the root account are erased and
`tesSUCCESS` returned (`AMMUtils.cpp:315-337`).
[ANALISIS] Success therefore removes exactly the pool
object and its pseudo-account; the pool's asset trust
lines are gone by then, and no assets are paid out to the
sender — deletion is pure ledger cleanup of an already
empty pool.

## A6. Per-trust-line deletion and owner-count release

[FAKTA] `deleteAMMTrustLine` returns `tecINTERNAL` for a
null or non-trust-line entry, for a missing low/high
account, or when both sides are AMM accounts (both carry
`sfAMMID`); `terNO_AMM` when neither side is an AMM or
when a named target AMM is neither side
(`View.cpp:3495-3526`; contract at
`include/xrpl/ledger/View.h:1141-1150`).
[FAKTA] It then calls `trustDelete`, which removes the
line from both owners' directories (either failure is
`tefBAD_LEDGER`) and erases the line
(`View.cpp:3528-3534,1885-1923`). Afterwards the non-AMM
side must carry its reserve flag (`lsfLowReserve` /
`lsfHighReserve`), else `tecINTERNAL`, and that side's
owner count is decremented by one
(`View.cpp:3536-3542`).
[ANALISIS] The reserve released by each deleted line goes
to the non-AMM counterparty, not to the AMMDelete sender.
Note the ordering: the reserve-flag check runs after
`trustDelete` has already mutated the sandbox, so its
`tecINTERNAL` is safe only because doApply discards the
sandbox on that result (A5).

## A7. Invariant: exactly one account root

[FAKTA] The `AccountRootsNotDeleted` invariant counts
deleted account roots; for a `mustDeleteAcct` transaction
with `tesSUCCESS` it requires exactly one, logging fatal
and failing on zero or more than one
(`InvariantCheck.cpp:451-499`, comment at 469-472 naming
AMMDelete). A non-success result such as `tecINCOMPLETE`
does not trigger that requirement, and zero roots deleted
is otherwise acceptable, while any root deletion by a
transaction without the privilege fails the invariant
(`InvariantCheck.cpp:487-499`).
[ANALISIS] This closes the loop on A5: the partial
`tecINCOMPLETE` path may delete many trust lines but no
account root, and the final `tesSUCCESS` call must delete
exactly the AMM pseudo-account — no more, no fewer.

## A8. Result codes and negative cases

[FAKTA] Malformed-class: `temDISABLED` (either gate
amendment off) and `temINVALID_FLAG` (non-universal flag)
(A1; `TER.h:111,114`). Preclaim: retryable `terNO_AMM`
(no pool for the pair, including same-issue or otherwise
unmatched pairs, A3-A4) and `tecAMM_NOT_EMPTY` = 167
(LP balance non-zero) (`TER.h:227,333`).
[FAKTA] Apply: `tecINCOMPLETE` = 169 (512-entry cap hit,
partial deletions committed, repeat the call),
`tecINTERNAL` = 144 (missing ltAMM/root at apply,
non-trust-line owned entry, non-zero trust-line balance,
dir-remove or empty-dir failure, malformed trust-line
sides, missing reserve flag), `tefBAD_LEDGER` (dangling
directory entry, trust-line dir-remove failure), and
`terNO_AMM` passthrough from `deleteAMMTrustLine`
(A5-A6; `TER.h:170,227,310,335`).
[ANALISIS] Negative-case summary: feature off, bad flag,
unknown pair, non-empty pool, oversized trust-line set
(incomplete, repeatable), non-zero line balance or foreign
owned object (internal, sandbox discarded, repeatably
blocked), and corrupted directory state (bad ledger).
No negative case pays out pool assets or deletes the
root account early: root erasure happens only on the
final successful pass (A5, A7).

## What this does not prove

- The harness is a synthetic branch model of the cited
  lines; it does not execute postfiatd, directory
  iteration order, `dirRemove`/`emptyDirDelete` internals,
  reserve arithmetic in drops, or ledger insertion, and
  does not observe a ledger. Directory-entry order in the
  cap cases is modelled, not measured.
- How a pool reaches zero LP-token balance (withdrawal,
  clawback paths) and whether residual pool-asset balances
  can remain at that point are out of scope; only the
  deletion rules given that state are covered.
- Amendment enablement (`featureAMM`, `fixUniversalNumber`)
  on any live network is not established; both gate
  branches are documented from source.
- Delegation permission semantics for a delegatable
  AMMDelete are cited at format level only, not modelled.
- AMMCreate/Deposit/Withdraw/Vote/Bid/Clawback and offer
  crossing against the pool are out of scope.
