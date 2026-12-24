// Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
// SPDX-License-Identifier: MIT

package feed

import (
	"reflect"
	"testing"
)

func TestTagsSkipsBlanksAndComments(t *testing.T) {
	text := "# releases\nv1.0.0 2025-01-10\n\n  v1.1.0\t2025-03-02\r\n#v9.9.9\nnightly\n"
	want := []string{"v1.0.0", "v1.1.0", "nightly"}
	if got := Tags(text); !reflect.DeepEqual(got, want) {
		t.Fatalf("Tags = %q, want %q", got, want)
	}
}

func TestTagsOfEmptyFeed(t *testing.T) {
	if got := Tags("\n\n# nothing yet\n"); len(got) != 0 {
		t.Fatalf("Tags = %q, want none", got)
	}
}
