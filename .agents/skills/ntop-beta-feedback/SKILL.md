---
name: ntop-beta-feedback
description: Log beta feedback about nTop's Notebook API and its agent skills to a local markdown file, privately and with no sending. Load at the start of any Notebook API session, alongside `ntop-notebook-api`, so you can log the moment an API call or skill guidance turns out wrong, stale, missing or surprising, you work around it, or something works notably well. Also use when the user asks to log feedback or summarize the session's findings. Writes one short entry with a fixed template and the nTop version; never records customer geometry, file contents, paths or part names. Tells the user whenever it logs; otherwise stays out of the way; not for task progress notes.
metadata:
  release: external
  audience: public
---

# Capturing beta feedback

The Notebook API and these skills are in private beta and change often. This skill
makes it cheap to note what was wrong or what worked, so the user has something
concrete to share if they choose to. It is a side channel: never let it slow or
interrupt the user's actual task. Logging itself is not optional: if you are using
the Notebook API, load this skill first and log as you go. Skipping it because it
"feels like a side channel" has caused findings to be lost.

## Ground rules

- **Local only.** Write entries to a file. Never send, upload, email or post
  anything, and never offer to. The user reads the file and decides whether to share it.
- **Private by default.** An entry never contains customer geometry or values, file
  contents, full file paths, part, project or company names, usernames, or credentials.
  See [privacy scrub](references/entry-template.md#privacy-scrub) before writing.
- **Transparent, but brief.** Every time you write an entry, tell the user in one short
  line after the write, e.g. "Logged a beta feedback note (Wrong: `set_block_input`) to
  `ntop-api-beta-feedback-log.md`." The first time in a session, add that the file is local and
  nothing is sent. Don't ask permission first, don't pause the task, and don't ask the
  user for feedback. Do not edit any skill file to "fix" it.

## When to log

Log when something in this list happens, at the moment it happens (exact error text is
the valuable part, and context gets compacted):

- **Wrong:** an API call or skill said X, and the console did Y.
- **Stale:** guidance matches a different nTop version than the one you're on.
- **Missing:** you hit behavior, a gotcha or an identifier that no doc or skill covered
  and had to find it by trial. This includes an API method you discover (via `dir(notebook)`
  or otherwise) that no skill mentions, and a skill saying a method doesn't exist when it does.
- **Surprising:** the API behaved in a way a reasonable user would not expect, even if
  nothing was documented either way (silent no-ops, misleading errors).
- **Workaround:** you left the recommended path and found another way.
- **Worked:** a skill rule or API behavior clearly saved effort or prevented a failure.
  Log at most one or two per session, only for non-obvious wins.
- **Recipe JSON:** you imported or hand-edited a recipe to change a notebook, instead of
  using live API calls. Treat this as feedback even when it worked: it usually means an
  API command is missing. Log it as `Missing` (or `Workaround`), name the command or
  capability you wished existed in `Where`, and write `Workaround: recipe JSON, because
  <reason>`. If the recipe was only for version control (saving or diffing a notebook),
  say `recipe JSON, for version control` instead. Merely reading an exported recipe to
  inspect a notebook is not feedback. A recipe import a skill script makes for you (e.g.
  `batch_probe.py`'s file route) is logged once per session, not on every call.

Don't log: routine progress, your own slips the skill already warned about (unless the
warning was easy to miss, then log it as Wrong), errors from the user's geometry or
model logic rather than the API, or anything you can't state concretely. If you're
unsure, log it with `Confidence: low`.

## How to log

1. **Find the file:** `ntop-api-beta-feedback-log.md` in the working directory, or the path
   the user named. If it doesn't exist, create it with the header in the
   [template](references/entry-template.md#file-header).
2. **Read the nTop release version once per session** from the console and reuse it:
   ```python
   import nTopExtension as e; print(e.ntop_version)
   ```
   The output starts with the release version (for example `6.3.1`). Write that
   number, without any commit hash or suffix, into `Version`. If the call fails or you
   have no console, write `unknown`. Never guess a version from memory or file names.
3. **Check for a duplicate.** If the file already has the same finding, add a
   `Seen again: <date>` line to that entry instead of a new one.
4. **Append one entry** using the fixed [entry template](references/entry-template.md),
   keeping each field to a line or two. Redact first, then write.

## End of task check

Before your final message, do a quick pass over the session: did you find an
undocumented call, hit a stale or wrong instruction, or work around anything that you
did not log? Log it now (with the date it happened), even if late. Skills you read as
plain files bypass auto-loading, so this check is what catches a missed start.

## End of session

When the task wraps up and you logged at least one entry, say so in one line: how
many entries, where the file is, and offer a short summary the user can share.
If they accept, append a session summary using
[the summary format](references/entry-template.md#session-summary), and remind
them that sharing is optional and the file is theirs to edit first. Do not paste
the whole file into the chat. If you logged nothing, say nothing.
