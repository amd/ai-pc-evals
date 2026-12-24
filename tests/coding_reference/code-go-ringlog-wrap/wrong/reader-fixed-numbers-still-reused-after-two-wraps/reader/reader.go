// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package reader follows a ring.Log: each Poll hands over the lines appended since the one before.
package reader

import "example.com/ringlog/ring"

// Reader remembers how far into a log one client has read.
type Reader struct {
	log    *ring.Log
	cursor uint64
}

// New returns a reader that starts before line 1.
func New(log *ring.Log) *Reader {
	return NewAt(log, 0)
}

// NewAt returns a reader that starts after the line numbered seq.
func NewAt(log *ring.Log, seq uint64) *Reader {
	return &Reader{log: log, cursor: seq}
}

// Cursor returns the number of the last line the reader has been given or has counted as dropped.
func (r *Reader) Cursor() uint64 { return r.cursor }

// Lag returns how many lines the log holds that the reader has not been given yet.
func (r *Reader) Lag() int {
	return len(r.log.Since(r.cursor))
}

// Poll returns the lines appended since the last Poll that the log still holds, oldest first, and how
// many lines in between were overwritten before the reader could have them.
func (r *Reader) Poll() (entries []ring.Entry, dropped uint64) {
	entries = r.log.Since(r.cursor)
	if len(entries) == 0 {
		return nil, 0
	}
	dropped = entries[0].Seq - r.cursor - 1
	r.cursor = entries[len(entries)-1].Seq
	return entries, dropped
}
