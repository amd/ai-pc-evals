// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package semver

import (
	"reflect"
	"testing"
)

func TestParse(t *testing.T) {
	v, err := Parse("v2.10.3-beta.1+linux.amd64")
	if err != nil {
		t.Fatal(err)
	}
	want := Version{Major: 2, Minor: 10, Patch: 3, Prerelease: []string{"beta", "1"}, Build: "linux.amd64"}
	if !reflect.DeepEqual(v, want) {
		t.Fatalf("Parse = %+v, want %+v", v, want)
	}
	if v.String() != "2.10.3-beta.1+linux.amd64" {
		t.Fatalf("String = %q", v.String())
	}
}

func TestParseRejects(t *testing.T) {
	for _, text := range []string{"", "1.2", "1.2.3.4", "1.x.3", "1.2.3-", "1.2.3-a..b", "1.2.3-a_b", "1.2.3+", "latest"} {
		if _, err := Parse(text); err == nil {
			t.Errorf("Parse(%q) gave no error", text)
		}
	}
}

func TestCompareCore(t *testing.T) {
	ordered := []string{"0.9.9", "1.0.0", "1.0.1", "1.2.0", "1.10.0", "2.0.0", "10.0.0"}
	for i := range ordered {
		for j := range ordered {
			a, _ := Parse(ordered[i])
			b, _ := Parse(ordered[j])
			want := order(i, j)
			if got := Compare(a, b); got != want {
				t.Errorf("Compare(%s, %s) = %d, want %d", ordered[i], ordered[j], got, want)
			}
		}
	}
}

func TestCompareNamedPrereleases(t *testing.T) {
	alpha, _ := Parse("3.1.0-alpha")
	beta, _ := Parse("3.1.0-beta")
	if Compare(alpha, beta) != -1 || Compare(beta, alpha) != 1 {
		t.Fatal("alpha must be older than beta")
	}
}

func TestCompareIgnoresBuild(t *testing.T) {
	a, _ := Parse("1.0.0+a")
	b, _ := Parse("1.0.0+b")
	if Compare(a, b) != 0 {
		t.Fatal("build must not matter")
	}
}

// order is -1, 0 or 1 as i comes before, with or after j.
func order(i, j int) int {
	switch {
	case i < j:
		return -1
	case i > j:
		return 1
	}
	return 0
}
