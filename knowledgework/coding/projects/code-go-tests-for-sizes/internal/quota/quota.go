// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package quota reads the per-user disk limits file and says who is over their limit.
package quota

import (
	"bufio"
	"fmt"
	"sort"
	"strings"

	"example.com/diskreport/internal/sizes"
)

// Limits maps a user name to the number of bytes they may use.
type Limits map[string]int64

// ReadLimits reads lines of the form "name size", such as "ada 20 GiB". Blank lines and lines starting
// with '#' are skipped. A name given twice is an error.
func ReadLimits(text string) (Limits, error) {
	limits := Limits{}
	scanner := bufio.NewScanner(strings.NewReader(text))
	for line := 1; scanner.Scan(); line++ {
		row := strings.TrimSpace(scanner.Text())
		if row == "" || strings.HasPrefix(row, "#") {
			continue
		}
		name, size, ok := strings.Cut(row, " ")
		if !ok {
			return nil, fmt.Errorf("line %d: want a name and a size", line)
		}
		if _, seen := limits[name]; seen {
			return nil, fmt.Errorf("line %d: %s has a limit already", line, name)
		}
		bytes, err := sizes.Parse(size)
		if err != nil {
			return nil, fmt.Errorf("line %d: %w", line, err)
		}
		limits[name] = bytes
	}
	return limits, scanner.Err()
}

// Over lists, by name, the users whose usage is above their limit, as "name: used of limit". A user with
// no limit is never over.
func Over(limits Limits, usage map[string]int64) []string {
	var names []string
	for name, used := range usage {
		if limit, ok := limits[name]; ok && used > limit {
			names = append(names, name)
		}
	}
	sort.Strings(names)
	out := make([]string, len(names))
	for i, name := range names {
		out[i] = fmt.Sprintf("%s: %s of %s", name, sizes.Format(usage[name]), sizes.Format(limits[name]))
	}
	return out
}
