// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package sizes

import (
	"errors"
	"testing"
)

func TestParseUnits(t *testing.T) {
	cases := map[string]int64{
		"0":       0,
		"512":     512,
		"7 B":     7,
		"1 KB":    1000,
		"1 MB":    1000000,
		"1 GB":    1000000000,
		"1 TB":    1000000000000,
		"1 KiB":   1024,
		"1 MiB":   1 << 20,
		"1 GiB":   1 << 30,
		"1 TiB":   1 << 40,
		"3 GiB":   3 << 30,
		"250 MB":  250000000,
		"1.0":     1,
		"1.5 KiB": 1536,
	}
	for text, want := range cases {
		got, err := Parse(text)
		if err != nil || got != want {
			t.Errorf("Parse(%q) = %d, %v; want %d", text, got, err, want)
		}
	}
}

func TestParseUnitsInAnyCase(t *testing.T) {
	for _, text := range []string{"2 kib", "2 KIB", "2 KiB", "2 kIb"} {
		if got, err := Parse(text); err != nil || got != 2048 {
			t.Errorf("Parse(%q) = %d, %v; want 2048", text, got, err)
		}
	}
	for _, text := range []string{"2 kb", "2 Kb", "2 KB"} {
		if got, err := Parse(text); err != nil || got != 2000 {
			t.Errorf("Parse(%q) = %d, %v; want 2000", text, got, err)
		}
	}
	if got, err := Parse("9 b"); err != nil || got != 9 {
		t.Errorf("Parse(\"9 b\") = %d, %v; want 9", got, err)
	}
}

func TestParseSpaces(t *testing.T) {
	for _, text := range []string{"20 GiB", "20GiB", "  20 GiB  ", "20   GiB", "\t20 GiB\n"} {
		if got, err := Parse(text); err != nil || got != 20<<30 {
			t.Errorf("Parse(%q) = %d, %v; want %d", text, got, err, int64(20<<30))
		}
	}
	for _, text := range []string{"2 0 GiB", "20 Gi B", "1 .5 KiB"} {
		if _, err := Parse(text); !errors.Is(err, ErrSyntax) {
			t.Errorf("Parse(%q) error = %v, want ErrSyntax", text, err)
		}
	}
}

func TestParseRoundsToTheNearestByteHalvesUp(t *testing.T) {
	cases := map[string]int64{
		"0.0004 KB": 0,
		"0.0005 KB": 1,
		"0.0006 KB": 1,
		"1.0004 KB": 1000,
		"1.0005 KB": 1001,
		"1.0015 KB": 1002,
		"0.5 KiB":   512,
		"0.1 KiB":   102, // 102.4
		"0.3 KiB":   307, // 307.2
		"0.7 KiB":   717, // 716.8
		"1.25 MB":   1250000,
		"2.5 GiB":   5 << 29,
	}
	for text, want := range cases {
		got, err := Parse(text)
		if err != nil || got != want {
			t.Errorf("Parse(%q) = %d, %v; want %d", text, got, err, want)
		}
	}
}

func TestParseRefusesTextThatIsNotASize(t *testing.T) {
	for _, text := range []string{
		"", "   ", "KiB", "abc", "1.5", "1.5 B", "0.5", ".5 KiB", "1. KiB", "1..5 KiB", "1.2.3 KiB",
		"-1", "-1 KiB", "+1 KiB", "1 KiBs", "1 K", "1 kilobyte", "1 PiB", "1,5 KiB", "0x10",
	} {
		got, err := Parse(text)
		if !errors.Is(err, ErrSyntax) {
			t.Errorf("Parse(%q) = %d, %v; want an error wrapping ErrSyntax", text, got, err)
		}
		if errors.Is(err, ErrRange) {
			t.Errorf("Parse(%q) error %v also wraps ErrRange", text, err)
		}
	}
}

func TestParseRange(t *testing.T) {
	if got, err := Parse("9223372036854775807"); err != nil || got != 9223372036854775807 {
		t.Errorf("the largest int64 = %d, %v", got, err)
	}
	if got, err := Parse("8388607 TiB"); err != nil || got != 8388607<<40 {
		t.Errorf("Parse(\"8388607 TiB\") = %d, %v", got, err)
	}
	for _, text := range []string{"9223372036854775808", "8388608 TiB", "9300000 TB", "99999999999999999999 KiB"} {
		got, err := Parse(text)
		if !errors.Is(err, ErrRange) || errors.Is(err, ErrSyntax) {
			t.Errorf("Parse(%q) = %d, %v; want an error wrapping only ErrRange", text, got, err)
		}
	}
}

func TestFormatBytes(t *testing.T) {
	cases := map[int64]string{0: "0 B", 1: "1 B", 999: "999 B", 1000: "1000 B", 1023: "1023 B"}
	for n, want := range cases {
		if got := Format(n); got != want {
			t.Errorf("Format(%d) = %q, want %q", n, got, want)
		}
	}
}

func TestFormatUnitsAndOneDecimal(t *testing.T) {
	cases := map[int64]string{
		1024:          "1.0 KiB",
		1536:          "1.5 KiB",
		10 << 10:      "10.0 KiB",
		1023 << 10:    "1023.0 KiB",
		1 << 20:       "1.0 MiB",
		5 << 29:       "2.5 GiB",
		1 << 40:       "1.0 TiB",
		1 << 50:       "1.0 PiB",
		1 << 60:       "1.0 EiB",
		3 << 60:       "3.0 EiB",
		1<<63 - 1:     "8.0 EiB",
		1536 << 40:    "1.5 PiB",
		1023<<50 + 17: "1023.0 PiB",
	}
	for n, want := range cases {
		if got := Format(n); got != want {
			t.Errorf("Format(%d) = %q, want %q", n, got, want)
		}
	}
}

func TestFormatRoundsToTheNearestTenthHalvesUp(t *testing.T) {
	cases := map[int64]string{
		1075:    "1.0 KiB", // 1.0498
		1076:    "1.1 KiB", // 1.0508
		1280:    "1.3 KiB", // exactly 1.25
		1331:    "1.3 KiB", // 1.2998
		1382:    "1.3 KiB", // 1.3496
		1383:    "1.4 KiB", // 1.3506
		2047:    "2.0 KiB", // 1.999
		3 << 18: "768.0 KiB",
	}
	for n, want := range cases {
		if got := Format(n); got != want {
			t.Errorf("Format(%d) = %q, want %q", n, got, want)
		}
	}
}

func TestFormatMovesUpAUnitInsteadOfWriting1024(t *testing.T) {
	cases := map[int64]string{
		1<<20 - 1:  "1.0 MiB",
		1<<20 - 51: "1.0 MiB",    // 1023.9502 KiB
		1<<20 - 52: "1023.9 KiB", // 1023.9492 KiB
		1<<30 - 1:  "1.0 GiB",
		1<<40 - 1:  "1.0 TiB",
	}
	for n, want := range cases {
		if got := Format(n); got != want {
			t.Errorf("Format(%d) = %q, want %q", n, got, want)
		}
	}
}

func TestFormatNegative(t *testing.T) {
	cases := map[int64]string{
		-1:           "-1 B",
		-1023:        "-1023 B",
		-1536:        "-1.5 KiB",
		-3 << 30:     "-3.0 GiB",
		-1 << 63:     "-8.0 EiB",
		-(1<<20 - 1): "-1.0 MiB",
	}
	for n, want := range cases {
		if got := Format(n); got != want {
			t.Errorf("Format(%d) = %q, want %q", n, got, want)
		}
	}
}

func TestParseReadsWhatFormatWrites(t *testing.T) {
	for _, n := range []int64{0, 5, 1023, 1024, 1536, 5 << 29, 1 << 40} {
		got, err := Parse(Format(n))
		if err != nil {
			t.Errorf("Parse(Format(%d)) error %v", n, err)
			continue
		}
		if n < 1024 && got != n {
			t.Errorf("Parse(Format(%d)) = %d", n, got)
		}
	}
}

func TestIsNumber(t *testing.T) {
	for _, s := range []string{"1", "1.5", "0.25"} {
		if !isNumber(s) {
			t.Errorf("isNumber(%q) is false", s)
		}
	}
	for _, s := range []string{"", ".5", "1.", "1.2.3", "-1"} {
		if isNumber(s) {
			t.Errorf("isNumber(%q) is true", s)
		}
	}
}
