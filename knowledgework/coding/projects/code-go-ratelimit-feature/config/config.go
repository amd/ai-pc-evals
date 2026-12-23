// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package config holds the settings of the request guard.
package config

import (
	"errors"
	"fmt"
)

// ErrInvalid is wrapped by every error Validate returns.
var ErrInvalid = errors.New("config: invalid")

// Config is how hard the guard limits requests.
type Config struct {
	// Rate is how many requests per second are let through in the long run.
	Rate float64
	// Burst is how many requests can go through at once after a quiet spell.
	Burst int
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
	return nil
}
