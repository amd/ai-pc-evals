// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package clock

import (
	"testing"
	"time"
)

func TestManualMovesOnlyWhenAdvanced(t *testing.T) {
	start := time.Date(2025, 3, 1, 12, 0, 0, 0, time.UTC)
	c := NewManual(start)
	if !c.Now().Equal(start) {
		t.Fatalf("Now = %v, want %v", c.Now(), start)
	}
	c.Advance(1500 * time.Millisecond)
	c.Advance(500 * time.Millisecond)
	if got := c.Now().Sub(start); got != 2*time.Second {
		t.Fatalf("moved %v, want 2s", got)
	}
}

func TestClocksSatisfyTheInterface(t *testing.T) {
	var _ Clock = System{}
	var _ Clock = NewManual(time.Time{})
}
