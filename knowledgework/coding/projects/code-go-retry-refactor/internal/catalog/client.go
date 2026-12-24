// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package catalog reads items from the shop's catalog API.
package catalog

import (
	"encoding/json"
	"errors"
	"fmt"
	"time"

	"example.com/shopsync/internal/transport"
)

// Item is one product in the catalog.
type Item struct {
	ID    string `json:"id"`
	Name  string `json:"name"`
	Cents int64  `json:"cents"`
}

// How the catalog client retries; the README has the rules.
const (
	attempts  = 4
	baseDelay = 100 * time.Millisecond
	maxDelay  = time.Second
)

var sleep = time.Sleep

// FetchItem reads one item, retrying temporary failures.
func FetchItem(src transport.Source, id string) (Item, error) {
	var body []byte
	var err error
	delay := baseDelay
	for attempt := 1; attempt <= attempts; attempt++ {
		body, err = src.Get("/items/" + id)
		if err == nil || !errors.Is(err, transport.ErrTemporary) {
			break
		}
		if attempt == attempts {
			break
		}
		sleep(delay)
		delay *= 2
		if delay > maxDelay {
			delay = maxDelay
		}
	}
	if err != nil {
		return Item{}, fmt.Errorf("catalog: item %s: %w", id, err)
	}
	var item Item
	if err := json.Unmarshal(body, &item); err != nil {
		return Item{}, fmt.Errorf("catalog: item %s: %w", id, err)
	}
	return item, nil
}
