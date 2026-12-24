// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package logmerge

import (
	"reflect"
	"testing"
)

func e(time int64, source, text string) Entry {
	return Entry{Time: time, Source: source, Text: text}
}

func TestMerge(t *testing.T) {
	web := []Entry{e(10, "web", "a"), e(20, "web", "b"), e(20, "web", "c"), e(40, "web", "d")}
	db := []Entry{e(5, "db", "x"), e(20, "db", "y")}
	queue := []Entry{e(20, "queue", "z"), e(50, "queue", "w")}
	got := Merge([][]Entry{web, db, nil, queue}, ByTime)
	want := []Entry{
		e(5, "db", "x"), e(10, "web", "a"),
		e(20, "web", "b"), e(20, "web", "c"), e(20, "db", "y"), e(20, "queue", "z"),
		e(40, "web", "d"), e(50, "queue", "w"),
	}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("Merge = %v, want %v", got, want)
	}
}

func TestMergeOfNothing(t *testing.T) {
	if got := Merge(nil, ByTime); len(got) != 0 {
		t.Fatalf("Merge(nil) = %v", got)
	}
	if got := Merge([][]Entry{{}, nil}, ByTime); len(got) != 0 {
		t.Fatalf("Merge of empty streams = %v", got)
	}
}

func TestTopN(t *testing.T) {
	entries := []Entry{e(30, "a", "1"), e(10, "a", "2"), e(20, "b", "3"), e(10, "c", "4"), e(20, "a", "5")}
	before := append([]Entry(nil), entries...)
	got := TopN(entries, 3, ByTime)
	want := []Entry{e(10, "a", "2"), e(10, "c", "4"), e(20, "b", "3")}
	if !reflect.DeepEqual(got, want) {
		t.Fatalf("TopN = %v, want %v", got, want)
	}
	if !reflect.DeepEqual(entries, before) {
		t.Fatalf("TopN changed its input: %v", entries)
	}
}

func TestTopNEdges(t *testing.T) {
	entries := []Entry{e(2, "a", "1"), e(1, "a", "2")}
	if got := TopN(entries, 0, ByTime); len(got) != 0 {
		t.Fatalf("TopN(0) = %v", got)
	}
	if got := TopN(entries, 5, ByTime); !reflect.DeepEqual(got, []Entry{e(1, "a", "2"), e(2, "a", "1")}) {
		t.Fatalf("TopN(5) = %v", got)
	}
}
