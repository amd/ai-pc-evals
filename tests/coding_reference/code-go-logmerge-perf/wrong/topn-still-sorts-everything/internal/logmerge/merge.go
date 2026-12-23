// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package logmerge

import (
	"container/heap"
	"sort"
)

// Merge combines streams that are each already in order under less into one stream in that order.
//
// Equal entries (neither is less than the other) come out in stream order: those of a lower stream
// index first, and those of one stream in their order within it. The streams are not changed.
func Merge(streams [][]Entry, less func(a, b Entry) bool) []Entry {
	total := 0
	h := &heads{streams: streams, less: less}
	for i, s := range streams {
		total += len(s)
		if len(s) > 0 {
			h.cursors = append(h.cursors, cursor{stream: i})
		}
	}
	heap.Init(h)
	out := make([]Entry, 0, total)
	for h.Len() > 0 {
		top := &h.cursors[0]
		out = append(out, streams[top.stream][top.pos])
		top.pos++
		if top.pos == len(streams[top.stream]) {
			heap.Pop(h)
		} else {
			heap.Fix(h, 0)
		}
	}
	return out
}

// cursor is the next unread entry of one stream.
type cursor struct {
	stream, pos int
}

// heads keeps the next entry of every stream that has one, the first in order on top.
type heads struct {
	streams [][]Entry
	cursors []cursor
	less    func(a, b Entry) bool
}

func (h *heads) Len() int { return len(h.cursors) }

func (h *heads) Less(i, j int) bool {
	a, b := h.cursors[i], h.cursors[j]
	ea, eb := h.streams[a.stream][a.pos], h.streams[b.stream][b.pos]
	if h.less(ea, eb) {
		return true
	}
	if h.less(eb, ea) {
		return false
	}
	return a.stream < b.stream
}

func (h *heads) Swap(i, j int) { h.cursors[i], h.cursors[j] = h.cursors[j], h.cursors[i] }

func (h *heads) Push(x any) { h.cursors = append(h.cursors, x.(cursor)) }

func (h *heads) Pop() any {
	last := h.cursors[len(h.cursors)-1]
	h.cursors = h.cursors[:len(h.cursors)-1]
	return last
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
