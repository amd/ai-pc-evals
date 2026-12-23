// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package config holds the settings of the request guard.
package config

import (
	"errors"
	"fmt"
	"time"
)

// ErrInvalid is wrapped by every error Validate returns.
var ErrInvalid = errors.New("config: invalid")

// Config is how hard the guard limits requests.
type Config struct {
	// Rate is how many requests per second are let through in the long run.
	Rate float64
	// Burst is how many requests can go through at once after a quiet spell.
	Burst int
	// PerKey gives every key a bucket of its own instead of one shared bucket.
	PerKey bool
	// IdleAfter, in per-key mode, is how long a key goes unused before a sweep forgets it; 0 keeps every key.
	IdleAfter time.Duration
	// SweepEvery, in per-key mode, sweeps after every SweepEvery-th request; 0 never sweeps by itself.
	SweepEvery int
}

// Default returns the settings the service ships with.
func Default() Config {
	return Config{Rate: 5, Burst: 10}
}

// Validate returns nil for settings the guard can run with, and otherwise an error that wraps
// ErrInvalid and names the setting that is wrong.
func (c Config) Validate() error {
	if !(c.Rate > 0) {
		return fmt.Errorf("%w: Rate must be greater than 0, got %v", ErrInvalid, c.Rate)
	}
	if c.Burst < 1 {
		return fmt.Errorf("%w: Burst must be at least 1, got %d", ErrInvalid, c.Burst)
	}
	if c.IdleAfter < 0 {
		return fmt.Errorf("%w: IdleAfter must not be negative, got %v", ErrInvalid, c.IdleAfter)
	}
	if c.SweepEvery < 0 {
		return fmt.Errorf("%w: SweepEvery must not be negative, got %d", ErrInvalid, c.SweepEvery)
	}
	if !c.PerKey && (c.IdleAfter != 0 || c.SweepEvery != 0) {
		return fmt.Errorf("%w: IdleAfter and SweepEvery need PerKey", ErrInvalid)
	}
	if c.SweepEvery > 0 && c.IdleAfter == 0 {
		return fmt.Errorf("%w: SweepEvery needs IdleAfter, or there is nothing to sweep", ErrInvalid)
	}
	return nil
}
