// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package logfile

import (
	"reflect"
	"strings"
	"testing"

	"example.com/nightlylogs/internal/logmerge"
)

func TestParse(t *testing.T) {
	log := "1700000000000 GET /cart took=12ms\r\n\n1700000000000 GET /home\n1700000000250 POST /pay took=340ms\n"
	got, err := Parse("web-1.log", strings.NewReader(log))
	if err != nil {
		t.Fatal(err)
	}
	want := []logmerge.Entry{
		{Time: 1700000000000, Source: "web-1.log", Text: "GET /cart took=12ms"},
		{Time: 1700000000000, Source: "web-1.log", Text: "GET /home"},
		{Time: 1700000000250, Source: "web-1.log", Text: "POST /pay took=340ms"},
	}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("Parse = %+v, want %+v", got, want)
	}
}

func TestParseRejectsALineThatGoesBackInTime(t *testing.T) {
	_, err := Parse("db.log", strings.NewReader("1700000000500 a\n1700000000400 b\n"))
	if err == nil || !strings.Contains(err.Error(), "db.log:2:") {
		t.Fatalf("err = %v, want one naming db.log:2", err)
	}
}

func TestParseRejectsALineWithoutATime(t *testing.T) {
	_, err := Parse("db.log", strings.NewReader("1700000000500 a\nstarting up\n"))
	if err == nil || !strings.Contains(err.Error(), "db.log:2: no time") {
		t.Fatalf("err = %v, want one naming db.log:2", err)
	}
}

func TestTook(t *testing.T) {
	cases := map[string]int64{"GET / took=12ms": 12, "took=0ms done": 0}
	for text, want := range cases {
		if got, ok := Took(logmerge.Entry{Text: text}); !ok || got != want {
			t.Errorf("Took(%q) = %d, %v; want %d", text, got, ok, want)
		}
	}
	for _, text := range []string{"GET /", "took=12s", "took=ms"} {
		if _, ok := Took(logmerge.Entry{Text: text}); ok {
			t.Errorf("Took(%q) found a duration", text)
		}
	}
}
