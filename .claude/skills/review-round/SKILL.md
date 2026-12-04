---
name: review-round
description: Use after every new drawing or render of the shoe, before Cassius sees it. Runs the full review round (side-by-side, code checks, separate reviewer agents, quoted verdicts, log) so no step is skipped.
---

# Review round (Shoe V2)

Ground rule 2 in `AGENTS.md`: the builder never reviews its own work, and Cassius sees nothing unreviewed.

1. **Before drawing:** run `gap-questioner`, `ergonomics-fit` and `electronics-integration` on any new placement or sensitive dimension. Ask Cassius their questions with AskUserQuestion. Draw anything unanswered in a "TO CONFIRM" colour.
2. **Code checks, quoted:** every "fits", "holds", "same scale" or "sized from" claim has a check in the script, and the output goes in the scales or checks file. No check, no claim.
3. **Side-by-side** with the lead reference (F3) at matched orientation. Say "orientation only" unless the camera angle matches too.
4. **Look at it yourself first** at full size. Fix obvious bugs before spending reviewer time, and say what you fixed.
5. **Dispatch in parallel, as separate agents:** `design-critic`, `antislop`, `good-quality`. Add `ergonomics-fit` and `electronics-integration` whenever parts, straps, the pod, the insert or the sole thickness changed. Give each one its previous findings so it can mark them fixed, partly fixed or not fixed.
6. **Verify reviewer claims before relaying them.** Reviewers can be wrong. Say which claims you checked and which you dispute.
7. **Quote the verdicts to Cassius:** score or PASS/FAIL, the key line, and the top fixes. Own any mistake in the first line and log it in `docs/MISTAKES.md`.
8. **Log** the round in `docs/LOG.md`, and Cassius's answers in `docs/decisions.md`.
