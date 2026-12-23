// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package reader

import (
	"reflect"
	"testing"

	"example.com/ringlog/ring"
)

func TestPollFollowsTheLog(t *testing.T) {
	log := ring.New(8)
	r := New(log)
	if entries, dropped := r.Poll(); len(entries) != 0 || dropped != 0 {
		t.Fatalf("Poll on an empty log = %v, %d", entries, dropped)
	}
	log.Append("boot")
	log.Append("listening")
	entries, dropped := r.Poll()
	want := []ring.Entry{{Seq: 1, Msg: "boot"}, {Seq: 2, Msg: "listening"}}
	if !reflect.DeepEqual(entries, want) || dropped != 0 {
		t.Fatalf("Poll = %v, %d; want %v, 0", entries, dropped, want)
	}
	if entries, _ := r.Poll(); len(entries) != 0 {
		t.Fatalf("second Poll = %v, want nothing new", entries)
	}
	log.Append("request 1")
	if r.Lag() != 1 {
		t.Fatalf("Lag = %d, want 1", r.Lag())
	}
	entries, _ = r.Poll()
	if len(entries) != 1 || entries[0].Seq != 3 || r.Cursor() != 3 {
		t.Fatalf("Poll = %v, cursor %d", entries, r.Cursor())
	}
}

func TestNewAtSkipsEarlierLines(t *testing.T) {
	log := ring.New(8)
	for _, msg := range []string{"a", "b", "c"} {
		log.Append(msg)
	}
	r := NewAt(log, 2)
	entries, dropped := r.Poll()
	if len(entries) != 1 || entries[0].Msg != "c" || dropped != 0 {
		t.Fatalf("Poll = %v, %d", entries, dropped)
	}
}

func TestFormat(t *testing.T) {
	if got := Format(ring.Entry{Seq: 42, Msg: "cache miss"}); got != "000042 cache miss" {
		t.Fatalf("Format = %q", got)
	}
}
