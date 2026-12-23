// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package digest builds the nightly report from the day's logs.
package digest

import (
	"fmt"
	"io"
	"time"

	"example.com/nightlylogs/internal/logmerge"
)

// Build returns the first limit entries of the timeline that merges every stream, in the order and
// with the ties that logmerge.Merge gives. With limit of 0 or less the result is empty.
func Build(streams [][]logmerge.Entry, less func(a, b logmerge.Entry) bool, limit int) []logmerge.Entry {
	if limit <= 0 {
		return []logmerge.Entry{}
	}
	return firstOf(timeline(streams, less), limit)
}

// Slowest returns the n entries that come first under slower (for example, the longest requests),
// in that order, as logmerge.TopN does.
func Slowest(entries []logmerge.Entry, n int, slower func(a, b logmerge.Entry) bool) []logmerge.Entry {
	return logmerge.TopN(entries, n, slower)
}

// Write prints one line per entry: the time in UTC, the source and the text.
func Write(w io.Writer, entries []logmerge.Entry) error {
	for _, e := range entries {
		stamp := time.UnixMilli(e.Time).UTC().Format("2006-01-02 15:04:05.000")
		if _, err := fmt.Fprintf(w, "%s  %-12s %s\n", stamp, e.Source, e.Text); err != nil {
			return err
		}
	}
	return nil
}
