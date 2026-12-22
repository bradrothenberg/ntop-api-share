# STE applied to code reviews

The rules are in the `ste-writing` skill, which encodes ASD-STE100 Issue 9 in
full: 53 rules in 9 sections, 8 general recommendations, and both dictionary
appendices. Load that skill for the rules. This file adds only what is
specific to a code review, and it does not repeat a rule that `ste-writing`
gives.

## Why the standard applies to software text

Rule 1.1 permits three classes of word: an approved word, a technical noun, or
a technical verb. Software vocabulary enters through the second and third.

- **Technical noun category 19** is computer science and ICT. `database`,
  `firewall`, `touchscreen` are the examples in the standard. `constraint`,
  `residual`, `parameter vector`, `head SHA`, `regression` enter the same way.
- **Technical verb category 2** is computer processes and applications:
  `boot`, `install`, `download`, `click`, `enter`. `compile`, `serialize`,
  `deserialize`, `commit`, `push`, `merge` enter the same way.
- **Category 7** covers mathematical, scientific, and engineering terms.
  `Jacobian`, `tolerance`, `coefficient`, `residual` enter here as well.

Rule 1.11 then applies: one item, one name, in the whole review. Rule 1.9 also
applies, so prefer the short name when two exist.

## A review is descriptive text, not a procedure

This distinction changes the limits, and it is easy to get wrong.

| Text | Class | Limit | Imperative |
|---|---|---|---|
| The review body | Descriptive | 25 words | Not permitted |
| A suggested fix, written as steps | Procedural | 20 words | Required |
| This skill's own instructions | Procedural | 20 words | Required |

Section 6 states that the imperative form is not permitted in descriptive
writing. A finding is descriptive: it says what the code does. Write "The
guard does not fire when the two crossings are equal." Do not write "Note that
the guard does not fire."

When you recommend a fix as a sequence of steps, that part is procedural. Use
the imperative there, and the 20-word limit.

## What is exempt from the word rules

Rule 1.14 says never to change the spelling inside quoted text. Technical noun
category 10 makes quoted text a technical noun. Together these protect
everything a review must reproduce exactly:

- an identifier: `crossings_on_line`, `TrimError::NothingToRemove`
- a file path and line reference: `crates/core/src/trim.rs:153`
- a specification clause: `SPEC R24`, `AT3`
- a code block, a command, and its output
- a measured number and its unit

Do not simplify a technical name, and do not write a description in place of
one. `neighbours` is `neighbours`, and its spelling stays as the code spells
it, even though Rule 1.14 asks for American spelling in the prose around it.

## Word counting in a review

Rules 8.4 to 8.7 decide the count. Three of them come up often here:

- A number with a unit is one word. `26.8 ms` is one word.
- Text in parentheses is one word.
- A hyphenated word is one word. `zero-length` is one word.

A colon ends a sentence for counting, and each item of a vertical list counts
on its own. A table row is a vertical list item.

## One name per item

Rule 1.11 requires one name for one item. Write the list before a long review,
and obey it.

| Item | Name to use | Names not to use |
|---|---|---|
| Incorrect behavior | defect | bug, issue, problem, gotcha |
| To cause a defect to occur | show | trigger, hit, catch, surface, expose |
| To stop a response | does not stop | hangs, spins, freezes, locks up |
| To remove from the model | remove | delete, drop, kill, clear, strip |
| A test that does not pass | fails | breaks, is red, blows up |
| To run a program | run | execute, fire, kick off, invoke |
| A limit value | boundary | edge, corner case, extreme |

Two more words to avoid, which the standard covers by other rules:

- `just`, `simply`, `obviously`, `clearly`. Each one tells the author that the
  defect was easy to see. That is not information, and it is frequently wrong.
- `should`. Rule 3.4 excludes it. Write `must` for a requirement, and write
  the plain present tense for a fact.

## Structure of a review

1. **Verdict.** One sentence. State the verdict, and state whether anything
   blocks the merge.
2. **Verified claims.** State what you ran, and what it produced.
3. **Each defect**, most severe first.
4. **What is correct**, where you tested it.

Rule 6.1 asks that information comes gradually, and Rule 6.5 asks for one
topic in a paragraph. A defect therefore takes one paragraph for each part:
the cause, the evidence, the reach, and the reason the tests passed.

### A defect, written to the rules

> ## The trim operation writes a line of zero length
>
> `neighbours` (`crates/core/src/trim.rs:153`) compares with `<=` on both
> sides. A pick that lands exactly on a crossing makes `lower` equal to
> `upper`. The piece between them is then empty.
>
> The same geometry, with a joint to a neighbour and without one:
>
> ```
> chained:    crossings [0.3, 1.0] -> Split, remainder length 0
> standalone: crossings [0.3]      -> Shortened
> ```
>
> The entity count increases from 9 to 12. The correct count is 9.
>
> Every polyline from the line tool is chained. A user finds this defect when
> the user trims a tail. The canvas does not show the line of zero length, the
> file keeps it, and `trim` refuses it through its own length guard. Only a
> delete operation removes it.
>
> The tests do not show this defect. Each test builds its target with a helper
> that makes one line, and the line tool makes a chain.

## Checklist

Content:

- [ ] Every claim comes from a command that I ran.
- [ ] Every defect has a reproduction.
- [ ] Every probe is deleted, and `git status --porcelain` gives no output.
- [ ] The verdict is in the first sentence.
- [ ] The attribution footer is the last line.

Language, in addition to the `ste-writing` checklist:

- [ ] The review body is descriptive, and it has no imperative.
- [ ] One name for one item, in the whole review.
- [ ] No semicolon.
- [ ] No `just`, `simply`, `obviously`, or `clearly`.
- [ ] Identifiers, paths, specification clauses, and output are exact.
- [ ] American spelling in the prose, and the code's own spelling in a
      quotation.
