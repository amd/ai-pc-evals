// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package release

import "testing"

func TestLatestStable(t *testing.T) {
	tags := []string{"v1.2.0", "nightly", "v1.10.0", "v1.9.3", "v2.0.0-beta.1"}
	got, ok := Latest(tags, false)
	if !ok || got != "v1.10.0" {
		t.Fatalf("Latest = %q, %v; want v1.10.0", got, ok)
	}
}

func TestLatestOfNothing(t *testing.T) {
	if got, ok := Latest([]string{"nightly", "v2.0.0-beta.1"}, false); ok || got != "" {
		t.Fatalf("Latest = %q, %v; want nothing", got, ok)
	}
}

func TestLatestKeepsFirstOfEqualVersions(t *testing.T) {
	got, _ := Latest([]string{"1.3.0+win", "v1.3.0", "1.3.0+mac"}, false)
	if got != "1.3.0+win" {
		t.Fatalf("Latest = %q, want 1.3.0+win", got)
	}
}

func TestNewer(t *testing.T) {
	newer, err := Newer("1.9.3", "v1.10.0")
	if err != nil || !newer {
		t.Fatalf("Newer = %v, %v", newer, err)
	}
	if newer, _ := Newer("1.10.0", "1.10.0"); newer {
		t.Fatal("a version is not newer than itself")
	}
	if _, err := Newer("1.10.0", "soon"); err == nil {
		t.Fatal("want an error for a candidate that is not a version")
	}
}
