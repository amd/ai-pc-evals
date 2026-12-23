// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package logfile reads the services' log files.
package logfile

import (
	"bufio"
	"fmt"
	"io"
	"strconv"
	"strings"

	"example.com/nightlylogs/internal/logmerge"
)

// Parse reads a log, one entry per line: the time in milliseconds since the Unix epoch, a space, and
// the text. Blank lines are skipped. Every entry gets source as its Source. A service writes its log
// in time order, so a line whose time is earlier than the line before it is an error, as is a line
// that does not start with a time.
func Parse(source string, r io.Reader) ([]logmerge.Entry, error) {
	var entries []logmerge.Entry
	scanner := bufio.NewScanner(r)
	scanner.Buffer(make([]byte, 64*1024), 1024*1024)
	line := 0
	for scanner.Scan() {
		line++
		text := strings.TrimRight(scanner.Text(), "\r")
		if strings.TrimSpace(text) == "" {
			continue
		}
		stamp, rest, _ := strings.Cut(text, " ")
		ms, err := strconv.ParseInt(stamp, 10, 64)
		if err != nil {
			return nil, fmt.Errorf("%s:%d: no time at the start of the line", source, line)
		}
		if n := len(entries); n > 0 && ms < entries[n-1].Time {
			return nil, fmt.Errorf("%s:%d: time goes back from %d to %d", source, line, entries[n-1].Time, ms)
		}
		entries = append(entries, logmerge.Entry{Time: ms, Source: source, Text: rest})
	}
	if err := scanner.Err(); err != nil {
		return nil, fmt.Errorf("%s: %w", source, err)
	}
	return entries, nil
}

// Took returns the duration a request line reports as "took=<n>ms", and whether it has one.
func Took(e logmerge.Entry) (int64, bool) {
	for _, field := range strings.Fields(e.Text) {
		if value, ok := strings.CutPrefix(field, "took="); ok {
			if ms, ok := strings.CutSuffix(value, "ms"); ok {
				if n, err := strconv.ParseInt(ms, 10, 64); err == nil {
					return n, true
				}
			}
		}
	}
	return 0, false
}
