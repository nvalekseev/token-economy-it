`retry.py` claims to be "Retry/backoff logic for failed charges" (`retry.py:1`), but it has no retry or backoff. It's an auto-generated benchmark fixture (`retry.py:3`).

What it does:
- It defines 10 nearly identical functions, `retry_op_0` to `retry_op_9` (`retry.py:18-235`).
- Each one raises `ValueError` if `payload` is empty.
- Each one gets rows from `_context_for` (`retry.py:7`), which ignores `payload` and always returns 5 fixed rows (`row0`–`row4`, values 0, 3, 6, 9, 12).
- Negative values become 0, then each value becomes `(value * factor) % 1000`. The factor is hardcoded per function (1–7, then 1–3).
- Each one calls `_persist(..., table="retry")`, then emits `events.emit("retry_op_N.done", count=...)` (from `core.events`) and returns the dict.

Problems:
- The `factor` and `table` parameters are never used.
- `_persist` (`retry.py:13`) only returns `len(rows)` and writes nothing. Its TODO says it would do one round-trip per row.
- A FIXME says negative values should be rejected upstream instead of clamped to 0 (`retry.py:31`).
