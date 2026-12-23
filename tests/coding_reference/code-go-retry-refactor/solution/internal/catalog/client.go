// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package catalog reads items from the shop's catalog API.
package catalog

import (
	"encoding/json"
	"fmt"
	"time"

	"example.com/shopsync/internal/retry"
	"example.com/shopsync/internal/transport"
)

// Item is one product in the catalog.
type Item struct {
	ID    string `json:"id"`
	Name  string `json:"name"`
	Cents int64  `json:"cents"`
}

// policy is how the catalog client retries; the README has the rules.
var policy = retry.Policy{Attempts: 4, Base: 100 * time.Millisecond, Max: time.Second}

// FetchItem reads one item, retrying temporary failures.
func FetchItem(src transport.Source, id string) (Item, error) {
	var body []byte
	err := retry.Do(policy, func() (err error) {
		body, err = src.Get("/items/" + id)
		return err
	})
	if err != nil {
		return Item{}, fmt.Errorf("catalog: item %s: %w", id, err)
	}
	var item Item
	if err := json.Unmarshal(body, &item); err != nil {
		return Item{}, fmt.Errorf("catalog: item %s: %w", id, err)
	}
	return item, nil
}
