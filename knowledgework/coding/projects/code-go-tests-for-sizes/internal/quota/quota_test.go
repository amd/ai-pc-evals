// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package quota

import (
	"errors"
	"reflect"
	"testing"

	"example.com/diskreport/internal/sizes"
)

func TestReadLimits(t *testing.T) {
	limits, err := ReadLimits("# limits\nada 20 GiB\n\ngrace 512MB\n")
	if err != nil {
		t.Fatal(err)
	}
	want := Limits{"ada": 20 << 30, "grace": 512_000_000}
	if !reflect.DeepEqual(limits, want) {
		t.Fatalf("ReadLimits = %v, want %v", limits, want)
	}
}

func TestReadLimitsRefusesABadSize(t *testing.T) {
	_, err := ReadLimits("ada 20 parsecs\n")
	if !errors.Is(err, sizes.ErrSyntax) {
		t.Fatalf("err = %v, want one wrapping sizes.ErrSyntax", err)
	}
}

func TestReadLimitsRefusesANameTwice(t *testing.T) {
	if _, err := ReadLimits("ada 1 GiB\nada 2 GiB\n"); err == nil {
		t.Fatal("a second limit for ada was accepted")
	}
}

func TestOver(t *testing.T) {
	limits := Limits{"ada": 1 << 30, "grace": 1 << 20}
	usage := map[string]int64{"ada": 1 << 29, "grace": 3 << 19, "linus": 1 << 40}
	got := Over(limits, usage)
	want := []string{"grace: 1.5 MiB of 1.0 MiB"}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("Over = %q, want %q", got, want)
	}
}
