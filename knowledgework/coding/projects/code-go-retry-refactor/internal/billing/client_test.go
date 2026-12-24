// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package billing

import (
	"errors"
	"fmt"
	"testing"

	"example.com/shopsync/internal/transport"
)

type answers map[string][]error

func (a answers) Get(path string) ([]byte, error) {
	if queued := a[path]; len(queued) > 0 {
		a[path] = queued[1:]
		return nil, queued[0]
	}
	return []byte(`{"number":"INV-9","cents":4500,"paid":true}`), nil
}

func TestFetchInvoice(t *testing.T) {
	invoice, err := FetchInvoice(answers{}, "INV-9")
	if err != nil || invoice != (Invoice{Number: "INV-9", Cents: 4500, Paid: true}) {
		t.Fatalf("FetchInvoice = %+v, %v", invoice, err)
	}
}

func TestFetchInvoiceRetriesATemporaryFailure(t *testing.T) {
	timeout := fmt.Errorf("read: %w", transport.ErrTemporary)
	src := answers{"/invoices/INV-9": {timeout}}
	if invoice, err := FetchInvoice(src, "INV-9"); err != nil || !invoice.Paid {
		t.Fatalf("FetchInvoice = %+v, %v", invoice, err)
	}
}

func TestFetchInvoiceReportsWhatFailed(t *testing.T) {
	bad := errors.New("bad gateway")
	src := answers{"/invoices/INV-1": {bad, bad, bad, bad, bad, bad}}
	_, err := FetchInvoice(src, "INV-1")
	if !errors.Is(err, bad) || err.Error() != "billing: invoice INV-1: bad gateway" {
		t.Fatalf("err = %v", err)
	}
}
