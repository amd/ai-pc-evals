// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package digest

import (
	"bytes"
	"reflect"
	"testing"

	"example.com/nightlylogs/internal/logmerge"
)

func e(time int64, source, text string) logmerge.Entry {
	return logmerge.Entry{Time: time, Source: source, Text: text}
}

func TestBuild(t *testing.T) {
	streams := [][]logmerge.Entry{
		{e(10, "web", "a"), e(30, "web", "b")},
		{e(10, "db", "x"), e(20, "db", "y")},
		{e(5, "queue", "z")},
	}
	got := Build(streams, logmerge.ByTime, 4)
	want := []logmerge.Entry{e(5, "queue", "z"), e(10, "web", "a"), e(10, "db", "x"), e(20, "db", "y")}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("Build = %v, want %v", got, want)
	}
	if got := Build(streams, logmerge.ByTime, 0); len(got) != 0 {
		t.Fatalf("Build with limit 0 = %v", got)
	}
	if got := Build(streams, logmerge.ByTime, 99); len(got) != 5 {
		t.Fatalf("Build with a large limit = %v", got)
	}
}

func TestWrite(t *testing.T) {
	var out bytes.Buffer
	if err := Write(&out, []logmerge.Entry{e(1700000000250, "web-1.log", "GET /")}); err != nil {
		t.Fatal(err)
	}
	want := "2023-11-14 22:13:20.250  web-1.log    GET /\n"
	if out.String() != want {
		t.Fatalf("Write = %q, want %q", out.String(), want)
	}
}
