// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package feed reads the release feed: a text file with one tag per line.
package feed

import "strings"

// Tags returns the tags listed in text, in order. Blank lines and lines that start with '#' are
// ignored, and so is anything after the first space or tab on a line (the feed puts a date there).
func Tags(text string) []string {
	var tags []string
	for _, line := range strings.Split(text, "\n") {
		line = strings.TrimSpace(strings.TrimSuffix(line, "\r"))
		if line == "" || strings.HasPrefix(line, "#") {
			continue
		}
		if cut := strings.IndexAny(line, " \t"); cut >= 0 {
			line = line[:cut]
		}
		tags = append(tags, line)
	}
	return tags
}
