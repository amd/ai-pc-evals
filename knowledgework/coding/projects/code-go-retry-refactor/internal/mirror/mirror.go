// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Package mirror copies what the nightly report needs from the shop: the items and the invoices it names.
package mirror

import (
	"example.com/shopsync/internal/billing"
	"example.com/shopsync/internal/catalog"
	"example.com/shopsync/internal/transport"
)

// Snapshot is what one run copied, and what it could not.
type Snapshot struct {
	Items    []catalog.Item
	Invoices []billing.Invoice
	Failed   []string
}

// Copy fetches each item and invoice in turn. A failure is listed in Failed and the run goes on.
func Copy(src transport.Source, itemIDs, invoiceNumbers []string) Snapshot {
	var snap Snapshot
	for _, id := range itemIDs {
		item, err := catalog.FetchItem(src, id)
		if err != nil {
			snap.Failed = append(snap.Failed, err.Error())
			continue
		}
		snap.Items = append(snap.Items, item)
	}
	for _, number := range invoiceNumbers {
		invoice, err := billing.FetchInvoice(src, number)
		if err != nil {
			snap.Failed = append(snap.Failed, err.Error())
			continue
		}
		snap.Invoices = append(snap.Invoices, invoice)
	}
	return snap
}
