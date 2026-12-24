// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package digest

import "example.com/nightlylogs/internal/logmerge"

// timeline merges every stream into one, stream by stream, so that a file added to the list later
// lands after the earlier ones among equal entries.
func timeline(streams [][]logmerge.Entry, less func(a, b logmerge.Entry) bool) []logmerge.Entry {
	merged := []logmerge.Entry{}
	for _, s := range streams {
		merged = logmerge.Merge([][]logmerge.Entry{merged, s}, less)
	}
	return merged
}

// firstOf returns the first limit entries of merged, or all of them when there are fewer.
func firstOf(merged []logmerge.Entry, limit int) []logmerge.Entry {
	if limit < len(merged) {
		return merged[:limit]
	}
	return merged
}
