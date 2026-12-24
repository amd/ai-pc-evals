// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package ring

// slot returns the place in msgs of the line that is offset lines after the oldest one held.
func (l *Log) slot(offset int) int {
	return (l.head + offset) % len(l.msgs)
}

// offset returns how many lines after the oldest one held the line numbered seq is.
func (l *Log) offset(seq uint64) int {
	return int(seq - l.First())
}

// First returns the sequence number of the oldest line held, or 0 when the log is empty.
func (l *Log) First() uint64 {
	if l.count == 0 {
		return 0
	}
	// Every line overwritten moves the oldest one held up by one number.
	return l.overwritten + 1
}

// Last returns the sequence number of the newest line held, or 0 when the log is empty.
func (l *Log) Last() uint64 {
	if l.count == 0 {
		return 0
	}
	return l.First() + uint64(l.count) - 1
}
