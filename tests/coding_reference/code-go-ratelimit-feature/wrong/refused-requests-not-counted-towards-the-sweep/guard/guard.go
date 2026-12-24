// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package guard puts a rate limit in front of request handlers.
package guard

import (
	"errors"
	"sync"

	"example.com/throttle/clock"
	"example.com/throttle/config"
	"example.com/throttle/limiter"
)

// ErrLimited is returned instead of calling the handler when a request is over the limit.
var ErrLimited = errors.New("guard: rate limit exceeded")

// Handler serves one request. key says who it is from: an API key, a user id or an address.
type Handler func(key string) error

// Guard limits the requests that reach the handlers it wraps. All handlers wrapped by one Guard
// share its limit: one bucket for everybody, or in per-key mode one bucket per key.
type Guard struct {
	bucket     *limiter.Bucket // shared mode
	keyed      *limiter.Keyed  // per-key mode
	sweepEvery int

	mu       sync.Mutex
	requests int
	allowed  uint64
	denied   uint64
}

// New returns a guard with the given settings, or the error of cfg.Validate().
func New(cfg config.Config, c clock.Clock) (*Guard, error) {
	if err := cfg.Validate(); err != nil {
		return nil, err
	}
	if cfg.PerKey {
		keyed := limiter.NewKeyed(cfg.Rate, cfg.Burst, cfg.IdleAfter, c)
		return &Guard{keyed: keyed, sweepEvery: cfg.SweepEvery}, nil
	}
	return &Guard{bucket: limiter.NewBucket(cfg.Rate, cfg.Burst, c)}, nil
}

// Wrap returns a handler that calls next for requests within the limit and returns what next
// returns, and returns ErrLimited without calling next for the others.
func (g *Guard) Wrap(next Handler) Handler {
	return func(key string) error {
		if !g.allow(key) {
			return ErrLimited
		}
		return next(key)
	}
}

func (g *Guard) allow(key string) bool {
	if g.keyed == nil {
		ok := g.bucket.Allow()
		g.mu.Lock()
		defer g.mu.Unlock()
		if ok {
			g.allowed++
		} else {
			g.denied++
		}
		return ok
	}
	ok := g.keyed.Allow(key)
	if !ok {
		return false
	}
	g.mu.Lock()
	g.requests++
	sweep := g.sweepEvery > 0 && g.requests%g.sweepEvery == 0
	g.mu.Unlock()
	if sweep {
		g.keyed.Sweep()
	}
	return ok
}

// Stats returns the guard's counters. In shared mode Keys and Evicted are 0.
func (g *Guard) Stats() limiter.Stats {
	if g.keyed != nil {
		return g.keyed.Stats()
	}
	g.mu.Lock()
	defer g.mu.Unlock()
	return limiter.Stats{Allowed: g.allowed, Denied: g.denied}
}

// Sweep removes the keys that have been idle for too long and returns how many. It does nothing
// in shared mode.
func (g *Guard) Sweep() int {
	if g.keyed == nil {
		return 0
	}
	return g.keyed.Sweep()
}
