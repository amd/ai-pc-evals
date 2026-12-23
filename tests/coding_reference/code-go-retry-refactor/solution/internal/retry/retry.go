// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package retry repeats a request that failed for a reason that may go away. The README has the rules.
package retry

import (
	"errors"
	"time"

	"example.com/shopsync/internal/transport"
)

// Policy is how one client retries.
type Policy struct {
	// Attempts is how many times the request is made at most, the first time included.
	Attempts int
	// Base is the wait before the second attempt; each later wait is twice the one before.
	Base time.Duration
	// Max is the longest any wait may be.
	Max time.Duration
}

// Sleep is how a retry waits. Every wait goes through it.
var Sleep = time.Sleep

// Do runs op until it succeeds, fails with an error that does not wrap transport.ErrTemporary, or has run
// p.Attempts times, and returns its last error (nil on success).
func Do(p Policy, op func() error) error {
	wait := p.Base
	var err error
	for attempt := 1; ; attempt++ {
		err = op()
		if err == nil || !errors.Is(err, transport.ErrTemporary) || attempt >= p.Attempts {
			return err
		}
		Sleep(min(wait, p.Max))
		wait *= 2
		if wait > p.Max {
			wait = p.Max
		}
	}
}
