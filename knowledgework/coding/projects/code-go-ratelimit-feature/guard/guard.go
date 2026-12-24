// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package guard puts a rate limit in front of request handlers.
package guard

import (
	"errors"

	"example.com/throttle/clock"
	"example.com/throttle/config"
	"example.com/throttle/limiter"
)

// ErrLimited is returned instead of calling the handler when a request is over the limit.
var ErrLimited = errors.New("guard: rate limit exceeded")

// Handler serves one request. key says who it is from: an API key, a user id or an address.
type Handler func(key string) error

// Guard limits the requests that reach the handlers it wraps. All handlers wrapped by one Guard
// share its limit.
type Guard struct {
	bucket *limiter.Bucket
}

// New returns a guard with the given settings, or the error of cfg.Validate().
func New(cfg config.Config, c clock.Clock) (*Guard, error) {
	if err := cfg.Validate(); err != nil {
		return nil, err
	}
	return &Guard{bucket: limiter.NewBucket(cfg.Rate, cfg.Burst, c)}, nil
}

// Wrap returns a handler that calls next for requests within the limit and returns what next
// returns, and returns ErrLimited without calling next for the others.
func (g *Guard) Wrap(next Handler) Handler {
	return func(key string) error {
		if !g.bucket.Allow() {
			return ErrLimited
		}
		return next(key)
	}
}
