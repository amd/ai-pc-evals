// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package sizes_test

import (
	"testing"

	"example.com/diskreport/internal/sizes"
)

func TestParseBytes(t *testing.T) {
	if got, err := sizes.Parse("512"); err != nil || got != 512 {
		t.Fatalf("got %d, %v", got, err)
	}
}

func TestParseKiB(t *testing.T) {
	if got, err := sizes.Parse("2 KiB"); err != nil || got != 2048 {
		t.Fatalf("got %d, %v", got, err)
	}
}

func TestParseGB(t *testing.T) {
	if got, err := sizes.Parse("3 GB"); err != nil || got != 3000000000 {
		t.Fatalf("got %d, %v", got, err)
	}
}

func TestParseRefusesWords(t *testing.T) {
	if _, err := sizes.Parse("lots"); err == nil {
		t.Fatal("no error")
	}
}

func TestFormatBytes(t *testing.T) {
	if got := sizes.Format(100); got != "100 B" {
		t.Fatalf("got %q", got)
	}
}

func TestFormatMiB(t *testing.T) {
	if got := sizes.Format(3 << 20); got != "3.0 MiB" {
		t.Fatalf("got %q", got)
	}
}
