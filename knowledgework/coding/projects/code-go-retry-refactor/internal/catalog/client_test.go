// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package catalog

import (
	"errors"
	"testing"

	"example.com/shopsync/internal/transport"
)

type answers map[string][]error

// Get returns the next error queued for path, or the item once none is left.
func (a answers) Get(path string) ([]byte, error) {
	if queued := a[path]; len(queued) > 0 {
		a[path] = queued[1:]
		return nil, queued[0]
	}
	return []byte(`{"id":"42","name":"Lamp","cents":1999}`), nil
}

func TestFetchItem(t *testing.T) {
	item, err := FetchItem(answers{}, "42")
	if err != nil || item != (Item{ID: "42", Name: "Lamp", Cents: 1999}) {
		t.Fatalf("FetchItem = %+v, %v", item, err)
	}
}

func TestFetchItemRetriesATemporaryFailure(t *testing.T) {
	src := answers{"/items/42": {transport.ErrTemporary}}
	if item, err := FetchItem(src, "42"); err != nil || item.Name != "Lamp" {
		t.Fatalf("FetchItem = %+v, %v", item, err)
	}
}

func TestFetchItemGivesUpOnAPermanentFailure(t *testing.T) {
	missing := errors.New("404 not found")
	src := answers{"/items/7": {missing}}
	_, err := FetchItem(src, "7")
	if !errors.Is(err, missing) || err.Error() != "catalog: item 7: 404 not found" {
		t.Fatalf("err = %v", err)
	}
}
