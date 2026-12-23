// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package reader

import (
	"fmt"

	"example.com/ringlog/ring"
)

// Format renders a line for the debug page: the sequence number padded to six digits, then the message.
func Format(e ring.Entry) string {
	return fmt.Sprintf("%06d %s", e.Seq, e.Msg)
}
