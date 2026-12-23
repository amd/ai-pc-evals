// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package logmerge

import "sort"

// Merge combines streams that are each already in order under less into one stream in that order.
//
// Equal entries (neither is less than the other) come out in stream order: those of a lower stream
// index first, and those of one stream in their order within it. The streams are not changed.
func Merge(streams [][]Entry, less func(a, b Entry) bool) []Entry {
	total := 0
	for _, s := range streams {
		total += len(s)
	}
	out := make([]Entry, 0, total)
	pos := make([]int, len(streams))
	for len(out) < total {
		best := -1
		for i, s := range streams {
			if pos[i] == len(s) {
				continue
			}
			if best < 0 || less(s[pos[i]], streams[best][pos[best]]) {
				best = i
			}
		}
		out = append(out, streams[best][pos[best]])
		pos[best]++
	}
	return out
}

// TopN returns the first n entries in order under less, in that order. Equal entries keep their
// order in entries. With n of 0 or less the result is empty; with n beyond len(entries) it holds
// every entry. The entries passed in are not changed.
func TopN(entries []Entry, n int, less func(a, b Entry) bool) []Entry {
	if n <= 0 {
		return []Entry{}
	}
	sorted := make([]Entry, len(entries))
	copy(sorted, entries)
	sort.SliceStable(sorted, func(i, j int) bool { return less(sorted[i], sorted[j]) })
	if n < len(sorted) {
		sorted = sorted[:n]
	}
	return sorted
}
