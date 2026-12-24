// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package transport is what the clients fetch through: the shop's HTTP API in production, a fake in tests.
package transport

import "errors"

// ErrTemporary is wrapped by every error that may go away if the same request is made again: a timeout, a
// dropped connection, a 503. Any other error will happen again however often the request is repeated.
var ErrTemporary = errors.New("temporary failure")

// Source fetches the body at a path, such as "/items/42".
type Source interface {
	Get(path string) ([]byte, error)
}
