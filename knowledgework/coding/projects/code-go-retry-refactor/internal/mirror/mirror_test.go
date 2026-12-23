// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package mirror

import (
	"errors"
	"reflect"
	"strings"
	"testing"

	"example.com/shopsync/internal/billing"
	"example.com/shopsync/internal/catalog"
)

type shop struct{}

func (shop) Get(path string) ([]byte, error) {
	switch {
	case path == "/items/1":
		return []byte(`{"id":"1","name":"Desk","cents":25000}`), nil
	case strings.HasPrefix(path, "/invoices/INV-"):
		number := strings.TrimPrefix(path, "/invoices/")
		return []byte(`{"number":"` + number + `","cents":100,"paid":false}`), nil
	}
	return nil, errors.New("404 not found")
}

func TestCopy(t *testing.T) {
	snap := Copy(shop{}, []string{"1", "2"}, []string{"INV-3"})
	want := Snapshot{
		Items:    []catalog.Item{{ID: "1", Name: "Desk", Cents: 25000}},
		Invoices: []billing.Invoice{{Number: "INV-3", Cents: 100}},
		Failed:   []string{"catalog: item 2: 404 not found"},
	}
	if !reflect.DeepEqual(snap, want) {
		t.Fatalf("Copy = %+v, want %+v", snap, want)
	}
}
