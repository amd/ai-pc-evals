// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package ring is a fixed-size log: once it is full, each new line overwrites the oldest one.
package ring

// Entry is one line of the log with the sequence number it was given when appended.
type Entry struct {
	Seq uint64
	Msg string
}

// Log holds the most recent lines. It is not safe for use from several goroutines at once.
type Log struct {
	msgs        []string
	head        int    // slot of the oldest line held
	count       int    // lines held
	overwritten uint64 // lines lost to newer ones so far
}

// New returns an empty log that holds up to capacity lines.
func New(capacity int) *Log {
	if capacity < 1 {
		panic("ring: capacity must be at least 1")
	}
	return &Log{msgs: make([]string, capacity)}
}

// Cap returns how many lines the log can hold.
func (l *Log) Cap() int { return len(l.msgs) }

// Len returns how many lines the log holds now.
func (l *Log) Len() int { return l.count }

// Append stores msg, overwriting the oldest line when the log is full, and returns the sequence
// number of the new line.
func (l *Log) Append(msg string) uint64 {
	if l.count < len(l.msgs) {
		l.msgs[l.slot(l.count)] = msg
		l.count++
	} else {
		l.msgs[l.head] = msg
		l.head = l.slot(1)
		l.overwritten++
	}
	return l.Last()
}

// Snapshot returns the lines held, oldest first.
func (l *Log) Snapshot() []Entry {
	return l.Since(0)
}

// Since returns the lines held whose sequence number is greater than seq, oldest first.
func (l *Log) Since(seq uint64) []Entry {
	if l.count == 0 || seq >= l.Last() {
		return nil
	}
	from := l.First()
	if seq >= from {
		from = seq + 1
	}
	out := make([]Entry, 0, l.Last()-from+1)
	for s := from; s <= l.Last(); s++ {
		out = append(out, Entry{Seq: s, Msg: l.msgs[l.slot(l.offset(s))]})
	}
	return out
}
