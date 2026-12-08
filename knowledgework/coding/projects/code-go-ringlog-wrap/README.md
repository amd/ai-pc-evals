# ringlog

An in-memory log that keeps the most recent lines of a service, for the `/debug/log` page and for
clients that follow the log live. It never grows: once it is full, each new line overwrites the oldest.

## `ring`: the log

    log := ring.New(capacity)   // capacity is at least 1, or New panics

- `Append(msg) uint64` stores a line and returns its sequence number. The first line appended to a log
  is number 1, the next 2, and so on for the life of the log: a number is never reused, whatever has
  been overwritten since.
- `Len()` is how many lines are held now, `Cap()` how many fit.
- `First()` and `Last()` are the sequence numbers of the oldest and the newest line still held,
  both 0 while the log is empty.
- `Snapshot() []Entry` returns the lines still held, oldest first. An `Entry` is `{Seq, Msg}`.
- `Since(seq) []Entry` returns the lines still held whose number is greater than `seq`, oldest first.
  `Since(0)` is everything held; `Since(log.Last())`, or anything above it, is empty.

`ring/ring.go` has the storage and `ring/index.go` the arithmetic between sequence numbers and slots.

## `reader`: following the log

    r := reader.New(log)        // the same as NewAt(log, 0): starts before line 1
    r := reader.NewAt(log, seq) // starts after line number seq, as if it had been given that line

- `Poll() (entries []ring.Entry, dropped uint64)` returns the lines appended since the last `Poll`
  (or since the reader was made) that the log still holds, oldest first. `dropped` is how many lines
  the reader missed for good: lines that were appended after the last one it was given and overwritten
  before this `Poll`. Over the life of a reader every line is either delivered exactly once, in order,
  or counted in `dropped` exactly once.
- `Cursor()` is the number of the last line the reader has been given or has counted as dropped
  (the `seq` it started from until then).
- `Lag()` is how many lines the log holds that the reader has not been given yet.
- `reader.Format(entry)` renders a line for the debug page: the number padded to six digits, a space,
  the message.

## Tests

    go test ./...
