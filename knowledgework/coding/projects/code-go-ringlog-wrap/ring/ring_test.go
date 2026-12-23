// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package ring

import (
	"reflect"
	"testing"
)

func TestNewRejectsZeroCapacity(t *testing.T) {
	defer func() {
		if recover() == nil {
			t.Fatal("New(0) did not panic")
		}
	}()
	New(0)
}

func TestEmptyLog(t *testing.T) {
	log := New(3)
	if log.Len() != 0 || log.Cap() != 3 || log.First() != 0 || log.Last() != 0 {
		t.Fatalf("empty log: Len %d Cap %d First %d Last %d", log.Len(), log.Cap(), log.First(), log.Last())
	}
	if len(log.Snapshot()) != 0 || len(log.Since(0)) != 0 {
		t.Fatal("an empty log has no lines")
	}
}

func TestAppendBeforeFull(t *testing.T) {
	log := New(4)
	for i, msg := range []string{"a", "b", "c"} {
		if seq := log.Append(msg); seq != uint64(i+1) {
			t.Fatalf("Append(%q) = %d, want %d", msg, seq, i+1)
		}
	}
	want := []Entry{{1, "a"}, {2, "b"}, {3, "c"}}
	if got := log.Snapshot(); !reflect.DeepEqual(got, want) {
		t.Fatalf("Snapshot = %v, want %v", got, want)
	}
	if got := log.Since(2); !reflect.DeepEqual(got, want[2:]) {
		t.Fatalf("Since(2) = %v, want %v", got, want[2:])
	}
}

func TestOldestLinesAreOverwritten(t *testing.T) {
	log := New(4)
	for _, msg := range []string{"a", "b", "c", "d", "e", "f"} {
		log.Append(msg)
	}
	want := []Entry{{3, "c"}, {4, "d"}, {5, "e"}, {6, "f"}}
	if got := log.Snapshot(); !reflect.DeepEqual(got, want) {
		t.Fatalf("Snapshot = %v, want %v", got, want)
	}
	if log.First() != 3 || log.Last() != 6 || log.Len() != 4 {
		t.Fatalf("First %d Last %d Len %d", log.First(), log.Last(), log.Len())
	}
	if got := log.Since(4); !reflect.DeepEqual(got, want[2:]) {
		t.Fatalf("Since(4) = %v, want %v", got, want[2:])
	}
	if got := log.Since(1); !reflect.DeepEqual(got, want) {
		t.Fatalf("Since(1) = %v, want %v", got, want)
	}
	if got := log.Since(6); len(got) != 0 {
		t.Fatalf("Since(6) = %v, want none", got)
	}
}
