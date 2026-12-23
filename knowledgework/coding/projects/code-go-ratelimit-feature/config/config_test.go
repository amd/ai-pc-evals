// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package config

import (
	"errors"
	"math"
	"testing"
)

func TestDefaultIsValid(t *testing.T) {
	if err := Default().Validate(); err != nil {
		t.Fatalf("Default().Validate() = %v", err)
	}
}

func TestValidateRejectsBadRateAndBurst(t *testing.T) {
	for _, c := range []Config{{Rate: 0, Burst: 5}, {Rate: -1, Burst: 5}, {Rate: math.NaN(), Burst: 5}, {Rate: 2, Burst: 0}} {
		err := c.Validate()
		if !errors.Is(err, ErrInvalid) {
			t.Errorf("Validate(%+v) = %v, want an error wrapping ErrInvalid", c, err)
		}
	}
}
