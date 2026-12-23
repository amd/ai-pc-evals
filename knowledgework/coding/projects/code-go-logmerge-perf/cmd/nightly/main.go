// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

// Command nightly prints the night's report from a folder of service logs.
//
//	nightly [-limit 5000] [-slowest 20] <folder>
package main

import (
	"flag"
	"fmt"
	"os"
	"path/filepath"
	"sort"

	"example.com/nightlylogs/internal/digest"
	"example.com/nightlylogs/internal/logfile"
	"example.com/nightlylogs/internal/logmerge"
)

func main() {
	limit := flag.Int("limit", 5000, "entries of the timeline to print")
	slowest := flag.Int("slowest", 20, "slowest requests to print")
	flag.Parse()
	if flag.NArg() != 1 {
		fmt.Fprintln(os.Stderr, "usage: nightly [-limit N] [-slowest N] <folder>")
		os.Exit(2)
	}
	if err := run(flag.Arg(0), *limit, *slowest); err != nil {
		fmt.Fprintln(os.Stderr, "nightly:", err)
		os.Exit(1)
	}
}

func run(folder string, limit, slowest int) error {
	paths, err := filepath.Glob(filepath.Join(folder, "*.log"))
	if err != nil {
		return err
	}
	sort.Strings(paths)
	var streams [][]logmerge.Entry
	var requests []logmerge.Entry
	for _, path := range paths {
		f, err := os.Open(path)
		if err != nil {
			return err
		}
		entries, err := logfile.Parse(filepath.Base(path), f)
		f.Close()
		if err != nil {
			return err
		}
		streams = append(streams, entries)
		for _, e := range entries {
			if _, ok := logfile.Took(e); ok {
				requests = append(requests, e)
			}
		}
	}
	fmt.Println("# Timeline")
	if err := digest.Write(os.Stdout, digest.Build(streams, logmerge.ByTime, limit)); err != nil {
		return err
	}
	fmt.Println("\n# Slowest requests")
	slower := func(a, b logmerge.Entry) bool {
		ta, _ := logfile.Took(a)
		tb, _ := logfile.Took(b)
		return ta > tb
	}
	return digest.Write(os.Stdout, digest.Slowest(requests, slowest, slower))
}
