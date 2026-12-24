// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package limiter

import (
	"sync"
	"time"

	"example.com/throttle/clock"
)

// Stats is a snapshot of a limiter's counters.
type Stats struct {
	Keys    int    // keys tracked right now
	Allowed uint64 // calls let through so far
	Denied  uint64 // calls refused so far
	Evicted uint64 // keys removed by Sweep so far
}

type keyedEntry struct {
	bucket   *Bucket
	lastUsed time.Time
}

// Keyed keeps one token bucket per key. It is safe for use from several goroutines.
type Keyed struct {
	mu      sync.Mutex
	clock   clock.Clock
	rate    float64
	burst   int
	idle    time.Duration
	entries map[string]*keyedEntry
	stats   Stats
}

// NewKeyed returns a limiter whose keys each get a bucket of rate tokens per second and burst
// tokens at most. Sweep forgets keys not used for idle; with idle of zero or less it forgets none.
func NewKeyed(rate float64, burst int, idle time.Duration, c clock.Clock) *Keyed {
	return &Keyed{clock: c, rate: rate, burst: burst, idle: idle, entries: map[string]*keyedEntry{}}
}

// Allow takes a token from key's bucket, making the bucket (full) if the key is new.
func (k *Keyed) Allow(key string) bool {
	k.mu.Lock()
	defer k.mu.Unlock()
	entry := k.entries[key]
	if entry == nil {
		entry = &keyedEntry{bucket: NewBucket(k.rate, k.burst, k.clock), lastUsed: k.clock.Now()}
		k.entries[key] = entry
	}
	if entry.bucket.Allow() {
		entry.lastUsed = k.clock.Now()
		k.stats.Allowed++
		return true
	}
	k.stats.Denied++
	return false
}

// Sweep removes the keys last used at least idle ago and returns how many it removed.
func (k *Keyed) Sweep() int {
	k.mu.Lock()
	defer k.mu.Unlock()
	if k.idle <= 0 {
		return 0
	}
	now := k.clock.Now()
	removed := 0
	for key, entry := range k.entries {
		if now.Sub(entry.lastUsed) >= k.idle {
			delete(k.entries, key)
			removed++
		}
	}
	k.stats.Evicted += uint64(removed)
	return removed
}

// Stats returns the counters as they are now.
func (k *Keyed) Stats() Stats {
	k.mu.Lock()
	defer k.mu.Unlock()
	out := k.stats
	out.Keys = len(k.entries)
	return out
}
