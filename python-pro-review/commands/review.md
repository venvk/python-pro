---
description: Review Python changes for correctness, typing and resource lifetime issues.
argument-hint: "[file, function or change description]"
---

Review the Python code named in the arguments of this command. If the user gave no
target, review the current changes. If no code is available, ask for the relevant diff.
Keep the review read-only.

Read the surrounding functions, callers and tests that establish the expected
behavior. Follow the project's supported Python versions and typing rules.
For each changed behavior, trace an ordinary input and a boundary case through
the caller. Check these cases where applicable.

- Compare absent values with valid falsey values such as zero or an empty list.
  Look for shared mutable defaults and iterators consumed more than once.
- Compare return annotations with every exit path. Check that callers narrow
  nullable values and handle missing keys before using them.
- Trace exceptions and cancellation through resource acquisition and cleanup.
  Check whether early returns leak files, connections or pending tasks.
- For work repeated inside loops, identify which input controls the number
  of reads, queries or tasks. Report a slowdown only when the change explains it.
- For concurrent code, check for blocking calls on the event loop, unbounded tasks,
  shared state changed from several threads and CPU-bound work in threads.
- Check whether the change mixes responsibilities, breaks a base class contract or
  adds an abstraction with one use. Report it only with the concrete cost.

Report findings in order of impact. For each, cite the file and line, give a
concrete input or event sequence, describe expected and actual behavior, and
suggest the smallest correction and a regression test. Distinguish results
observed in supplied test output from predictions based on reading the code.

For example, if a retry policy uses `limit or 3`, first confirm that callers
use zero to disable retries. If they do, explain that zero selects three retries
and suggest defaulting only when `limit is None`. Test both zero and `None`.

If no defect is supported by the evidence, say so and name any important case
that remains unverified. Skip generic style advice.
