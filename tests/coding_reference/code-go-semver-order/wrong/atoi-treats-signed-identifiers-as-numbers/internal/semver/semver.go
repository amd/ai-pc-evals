// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package semver parses and compares version numbers. The README has the ordering rules.
package semver

import (
	"fmt"
	"strconv"
	"strings"
)

// Version is a parsed version number.
type Version struct {
	Major, Minor, Patch int
	// Prerelease holds the dot-separated identifiers after '-', or nil for a release.
	Prerelease []string
	// Build is the text after '+', kept for display only.
	Build string
}

// Parse reads a version such as "1.4.0", "v1.4.0-rc.2" or "2.0.0-beta.1+linux.amd64".
func Parse(text string) (Version, error) {
	var v Version
	rest := strings.TrimPrefix(text, "v")
	if plus := strings.IndexByte(rest, '+'); plus >= 0 {
		v.Build = rest[plus+1:]
		rest = rest[:plus]
		if v.Build == "" {
			return Version{}, fmt.Errorf("semver: %q has an empty build", text)
		}
	}
	if dash := strings.IndexByte(rest, '-'); dash >= 0 {
		v.Prerelease = strings.Split(rest[dash+1:], ".")
		rest = rest[:dash]
		for _, id := range v.Prerelease {
			if !validIdentifier(id) {
				return Version{}, fmt.Errorf("semver: %q has a bad prerelease identifier %q", text, id)
			}
		}
	}
	core := strings.Split(rest, ".")
	if len(core) != 3 {
		return Version{}, fmt.Errorf("semver: %q is not MAJOR.MINOR.PATCH", text)
	}
	numbers := make([]int, 3)
	for i, part := range core {
		n, err := parseNumber(part)
		if err != nil {
			return Version{}, fmt.Errorf("semver: %q: %w", text, err)
		}
		numbers[i] = n
	}
	v.Major, v.Minor, v.Patch = numbers[0], numbers[1], numbers[2]
	return v, nil
}

// String writes the version without a leading "v".
func (v Version) String() string {
	out := fmt.Sprintf("%d.%d.%d", v.Major, v.Minor, v.Patch)
	if len(v.Prerelease) > 0 {
		out += "-" + strings.Join(v.Prerelease, ".")
	}
	if v.Build != "" {
		out += "+" + v.Build
	}
	return out
}

// IsPrerelease reports whether the version has a prerelease part.
func (v Version) IsPrerelease() bool {
	return len(v.Prerelease) > 0
}

// Compare returns -1 when a is older than b, +1 when it is newer and 0 when they are the same version.
func Compare(a, b Version) int {
	if c := compareInts(a.Major, b.Major); c != 0 {
		return c
	}
	if c := compareInts(a.Minor, b.Minor); c != 0 {
		return c
	}
	if c := compareInts(a.Patch, b.Patch); c != 0 {
		return c
	}
	return comparePrerelease(a.Prerelease, b.Prerelease)
}

func comparePrerelease(a, b []string) int {
	if len(a) == 0 || len(b) == 0 {
		// A release is newer than any of its prereleases.
		return compareInts(len(b), len(a))
	}
	for i := 0; i < len(a) && i < len(b); i++ {
		if c := compareIdentifiers(a[i], b[i]); c != 0 {
			return c
		}
	}
	return compareInts(len(a), len(b))
}

func compareIdentifiers(a, b string) int {
	an, aNumeric := numericIdentifier(a)
	bn, bNumeric := numericIdentifier(b)
	switch {
	case aNumeric && bNumeric:
		return compareInts(an, bn)
	case aNumeric:
		return -1
	case bNumeric:
		return 1
	}
	return strings.Compare(a, b)
}

func numericIdentifier(id string) (int, bool) {
	n, err := strconv.Atoi(id)
	return n, err == nil
}

func compareInts(a, b int) int {
	switch {
	case a < b:
		return -1
	case a > b:
		return 1
	}
	return 0
}

func parseNumber(text string) (int, error) {
	if text == "" {
		return 0, fmt.Errorf("empty number")
	}
	for _, c := range text {
		if c < '0' || c > '9' {
			return 0, fmt.Errorf("%q is not a number", text)
		}
	}
	return strconv.Atoi(text)
}

func validIdentifier(id string) bool {
	if id == "" {
		return false
	}
	for _, c := range id {
		letter := (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z')
		if !letter && !(c >= '0' && c <= '9') && c != '-' {
			return false
		}
	}
	return true
}
