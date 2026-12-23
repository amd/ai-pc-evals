// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package logmerge combines log entries from many sources into one timeline.
package logmerge

// Entry is one line of a log.
type Entry struct {
	Time   int64  // milliseconds since the Unix epoch
	Source string // the file the line came from
	Text   string // the rest of the line
}

// ByTime orders entries by their time alone: entries with the same time are equal.
func ByTime(a, b Entry) bool {
	return a.Time < b.Time
}
