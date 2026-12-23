// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package limiter has the token bucket the request guard is built on.
package limiter

import (
	"sync"

	"example.com/throttle/clock"
)

// Bucket is a token bucket. It starts full with burst tokens, gains rate tokens per second up to
// burst, and each allowed call takes one token. It is safe for use from several goroutines.
type Bucket struct {
	mu     sync.Mutex
	clock  clock.Clock
	rate   float64
	burst  float64
	tokens float64
	last   int64 // when tokens was last brought up to date, in nanoseconds since the Unix epoch
}

// NewBucket returns a full bucket that refills at rate tokens per second and holds up to burst.
func NewBucket(rate float64, burst int, c clock.Clock) *Bucket {
	return &Bucket{clock: c, rate: rate, burst: float64(burst), tokens: float64(burst), last: c.Now().UnixNano()}
}

// Allow takes one token and reports true, or reports false when less than one token is left.
func (b *Bucket) Allow() bool {
	b.mu.Lock()
	defer b.mu.Unlock()
	b.refill()
	if b.tokens < 1 {
		return false
	}
	b.tokens--
	return true
}

// Tokens returns how many tokens the bucket holds now.
func (b *Bucket) Tokens() float64 {
	b.mu.Lock()
	defer b.mu.Unlock()
	b.refill()
	return b.tokens
}

func (b *Bucket) refill() {
	now := b.clock.Now().UnixNano()
	if now <= b.last {
		return
	}
	b.tokens += float64(now-b.last) / 1e9 * b.rate
	if b.tokens > b.burst {
		b.tokens = b.burst
	}
	b.last = now
}
