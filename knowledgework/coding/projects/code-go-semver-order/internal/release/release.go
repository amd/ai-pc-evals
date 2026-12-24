// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package release picks which release to offer.
package release

import (
	"fmt"

	"example.com/upcheck/internal/semver"
)

// Latest returns the tag of the newest version in tags, as written, and true. Tags that are not
// versions are skipped, and so are prereleases unless includePrerelease is set. It returns "" and
// false when nothing is left. Of two tags for the same version the first one wins.
func Latest(tags []string, includePrerelease bool) (string, bool) {
	var best semver.Version
	bestTag, found := "", false
	for _, tag := range tags {
		v, err := semver.Parse(tag)
		if err != nil {
			continue
		}
		if v.IsPrerelease() && !includePrerelease {
			continue
		}
		if !found || semver.Compare(v, best) > 0 {
			best, bestTag, found = v, tag, true
		}
	}
	return bestTag, found
}

// Newer reports whether candidate is a newer version than current.
func Newer(current, candidate string) (bool, error) {
	cur, err := semver.Parse(current)
	if err != nil {
		return false, fmt.Errorf("release: current version: %w", err)
	}
	cand, err := semver.Parse(candidate)
	if err != nil {
		return false, fmt.Errorf("release: candidate version: %w", err)
	}
	return semver.Compare(cand, cur) > 0, nil
}
