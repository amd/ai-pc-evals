# Copyright(C) 2026 Advanced Micro Devices, Inc. All rights reserved.
# SPDX-License-Identifier: MIT
"""Render a deliverable to one PNG per slide or page, as a person would see it.

usage: python tools/render.py <file> <out-dir> [--backend auto|office|libreoffice] [--dpi 110]

Everything goes through PDF: Office (PowerShell COM, Windows) or LibreOffice converts
pptx/docx/xlsx, Chrome prints html, and pypdfium2 (PDFium) rasterises the pages. Images pass through.
With --backend auto, a Windows PC without Office (its COM classes not registered) falls back to
LibreOffice when soffice is found. A 3D model (.glb) is drawn from four fixed views with numpy and Pillow.
The source is copied first, so a deliverable is never opened in place.
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

OFFICE = {".pptx", ".ppt", ".docx", ".doc", ".xlsx", ".xlsm", ".xls"}
HTML = {".html", ".htm"}
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
MODELS = {".glb"}
CONVERT_TIMEOUT_S = 180
MAX_PAGES = 40


def find_chrome() -> str:
    """CHROME_PATH, else Chrome or Chromium on PATH (Linux, macOS), else Chrome's default Windows install."""
    if os.environ.get("CHROME_PATH"):
        return os.environ["CHROME_PATH"]
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        if shutil.which(name):
            return shutil.which(name)
    return r"C:\Program Files\Google\Chrome\Application\chrome.exe"


CHROME = find_chrome()

# Opens a copy read-only and invisible, exports PDF, closes it. PowerPoint and Word are
# single-instance, so the app may be the user's own: quit it only if nothing else is open.
_PS_EXPORT = r"""
$ErrorActionPreference = 'Stop'
$kind, $src, $pdf = $args
switch ($kind) {
  'ppt' { $app = New-Object -ComObject PowerPoint.Application
          try { $doc = $app.Presentations.Open($src, -1, 0, 0); $doc.SaveAs($pdf, 32); $doc.Close() }
          finally { if ($app.Presentations.Count -eq 0) { $app.Quit() } } }
  'doc' { $app = New-Object -ComObject Word.Application; $app.DisplayAlerts = 0
          try { $doc = $app.Documents.Add($src, $false, 0, $false); $doc.ExportAsFixedFormat($pdf, 17); $doc.Close(0) }
          finally { if ($app.Documents.Count -eq 0) { $app.Quit() } } }
  'xls' { $app = New-Object -ComObject Excel.Application; $app.DisplayAlerts = $false
          try { $doc = $app.Workbooks.Open($src, 0, $true); $doc.ExportAsFixedFormat(0, $pdf); $doc.Close($false) }
          finally { if ($app.Workbooks.Count -eq 0) { $app.Quit() } } }
}
"""


class RenderError(RuntimeError):
    pass


class OfficeMissing(RenderError):
    """The Office export failed because Office isn't installed or its COM classes aren't registered."""


RENDERER_HINT = "install Microsoft Office or LibreOffice, or pass --backend libreoffice"
# What PowerShell prints when New-Object -ComObject finds no registered Office class.
_OFFICE_MISSING = re.compile(
    r"REGDB_E_CLASSNOTREG|80040154|Class not registered|Cannot load COM type", re.I)
# Set once an auto-mode Office export finds Office missing, so later renders go straight to LibreOffice.
_office_missing = False


def office_kind(suffix: str) -> str:
    return {".pptx": "ppt", ".ppt": "ppt", ".docx": "doc", ".doc": "doc"}.get(suffix, "xls")


def soffice() -> str | None:
    for name in ("soffice", "libreoffice"):
        if shutil.which(name):
            return shutil.which(name)
    for p in (r"C:\Program Files\LibreOffice\program\soffice.exe", "/Applications/LibreOffice.app/Contents/MacOS/soffice"):
        if Path(p).is_file():
            return p
    return None


def pick_backend(backend: str) -> str:
    if backend != "auto":
        return backend
    if sys.platform == "win32" and not _office_missing:
        return "office"
    if soffice():
        return "libreoffice"
    raise RenderError(f"no renderer: {RENDERER_HINT}")


def _run(cmd: list[str], what: str) -> None:
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=CONVERT_TIMEOUT_S)
    except subprocess.TimeoutExpired as e:
        raise RenderError(f"{what} did not finish in {CONVERT_TIMEOUT_S}s") from e
    except FileNotFoundError as e:
        raise RenderError(f"{what}: {cmd[0]} not found") from e
    if out.returncode != 0:
        detail = (out.stderr or out.stdout or "").strip()
        msg = f"{what} exited {out.returncode}: {detail[-500:]}"
        if _OFFICE_MISSING.search(detail):
            raise OfficeMissing(f"{msg}\nMicrosoft Office is not installed or not registered")
        raise RenderError(msg)


def _office_export(src: Path, pdf: Path, work: Path) -> None:
    script = work / "export.ps1"
    script.write_text(_PS_EXPORT, encoding="utf-8")
    _run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
          str(script), office_kind(src.suffix.lower()), str(src.resolve()), str(pdf.resolve())],
         f"Office export of {src.name}")


def _libreoffice_export(src: Path, work: Path) -> None:
    exe = soffice()
    if not exe:
        raise RenderError(f"LibreOffice (soffice) not found: {RENDERER_HINT}")
    _run([exe, "--headless", f"-env:UserInstallation={(work / 'lo-profile').resolve().as_uri()}",
          "--convert-to", "pdf", "--outdir", str(work), str(src)], f"LibreOffice export of {src.name}")


def _convert_office(src: Path, pdf: Path, work: Path, backend: str) -> None:
    """Office or LibreOffice; auto mode falls back to LibreOffice when Office isn't installed."""
    global _office_missing
    if pick_backend(backend) == "libreoffice":
        _libreoffice_export(src, work)
        return
    try:
        _office_export(src, pdf, work)
    except OfficeMissing as e:
        if backend != "auto":
            raise RenderError(f"{e}: {RENDERER_HINT}") from e
        _office_missing = True
        if not soffice():
            raise RenderError(f"{e}, and LibreOffice (soffice) was not found: {RENDERER_HINT}") from e
        print("note: Microsoft Office is not available; rendering with LibreOffice", file=sys.stderr)
        _libreoffice_export(src, work)


def to_pdf(src: Path, work: Path, backend: str) -> Path:
    """A PDF of *src* inside *work*; *src* is already a private copy."""
    suffix = src.suffix.lower()
    pdf = work / (src.stem + ".pdf")
    if suffix == ".pdf":
        return src
    if suffix in HTML:
        if not Path(CHROME).is_file() and not shutil.which(CHROME):
            raise RenderError(f"Chrome not found at {CHROME}; set CHROME_PATH")
        _run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
              f"--print-to-pdf={pdf}", src.resolve().as_uri()], "Chrome print-to-pdf")
    elif suffix in OFFICE:
        if suffix in (".pptx", ".docx", ".xlsx", ".xlsm") and not zipfile.is_zipfile(src):
            raise RenderError(f"not a real {suffix} file (text saved under a {suffix} name?)")
        _convert_office(src, pdf, work, backend)
    else:
        raise RenderError(f"can't render {suffix} files")
    if not pdf.is_file():
        raise RenderError(f"no PDF was produced for {src.name}")
    return pdf


def pdf_to_pngs(pdf: Path, out_dir: Path, stem: str, dpi: int) -> list[Path]:
    import pypdfium2 as pdfium

    out = []
    doc = pdfium.PdfDocument(pdf)
    try:
        if len(doc) > MAX_PAGES:
            print(f"warning: {pdf.name} has {len(doc)} pages; rendering the first {MAX_PAGES}", file=sys.stderr)
        for i in range(min(len(doc), MAX_PAGES)):
            png = out_dir / f"{stem}-p{i + 1:02d}.png"
            doc[i].render(scale=dpi / 72).to_pil().convert("RGB").save(png)
            out.append(png)
    finally:
        doc.close()
    return out


def _glb_triangles(path: Path):
    """A binary glTF's triangles in world space, each with its material's base colour: (n, 3, 3) and (n, 3)."""
    import json
    import struct

    import numpy as np

    data = path.read_bytes()
    if data[:4] != b"glTF":
        raise RenderError(f"{path.name} is not a binary glTF file")
    doc, binary, pos = {}, b"", 12
    while pos + 8 <= len(data):
        size, kind = struct.unpack_from("<II", data, pos)
        chunk = data[pos + 8:pos + 8 + size]
        doc = json.loads(chunk.decode("utf-8").rstrip(" \x00")) if kind == 0x4E4F534A else doc
        binary = chunk if kind == 0x004E4942 else binary
        pos += 8 + size
    kinds = {5120: "i1", 5121: "u1", 5122: "i2", 5123: "u2", 5125: "u4", 5126: "f4"}
    width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}

    def read(index):
        acc = doc["accessors"][index]
        view = doc["bufferViews"][acc["bufferView"]]
        dtype, n = np.dtype(kinds[acc["componentType"]]).newbyteorder("<"), width[acc["type"]]
        stride = view.get("byteStride") or dtype.itemsize * n
        start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
        rows = [np.frombuffer(binary, dtype, n, start + i * stride) for i in range(acc["count"])]
        return np.array(rows).reshape(acc["count"], n)

    def local(node):
        if "matrix" in node:
            return np.array(node["matrix"], float).reshape(4, 4).T
        x, y, z, w = node.get("rotation", [0, 0, 0, 1])
        rot = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        m = np.eye(4)
        m[:3, :3] = rot * np.array(node.get("scale", [1, 1, 1]))
        m[:3, 3] = node.get("translation", [0, 0, 0])
        return m

    tris, colours = [], []
    nodes = doc.get("nodes", [])

    def walk(i, parent):
        world = parent @ local(nodes[i])
        for prim in doc["meshes"][nodes[i]["mesh"]]["primitives"] if "mesh" in nodes[i] else []:
            if prim.get("mode", 4) != 4:
                continue
            pts = read(prim["attributes"]["POSITION"])[:, :3].astype(float)
            pts = (np.c_[pts, np.ones(len(pts))] @ world.T)[:, :3]
            idx = read(prim["indices"]).ravel() if "indices" in prim else np.arange(len(pts))
            mat = (doc.get("materials") or [{}] * (prim.get("material", 0) + 1))[prim.get("material", 0)]
            base = mat.get("pbrMetallicRoughness", {}).get("baseColorFactor", [0.7, 0.7, 0.7, 1])[:3]
            tris.append(pts[idx[: len(idx) // 3 * 3]].reshape(-1, 3, 3))
            colours.append(np.tile(base, (len(tris[-1]), 1)))
        for child in nodes[i].get("children", []):
            walk(child, world)

    scenes = doc.get("scenes") or [{"nodes": list(range(len(nodes)))}]
    for root in scenes[doc.get("scene", 0)].get("nodes", []):
        walk(root, np.eye(4))
    if not tris:
        raise RenderError(f"{path.name} has no triangles to render")
    return np.concatenate(tris), np.concatenate(colours)


#: The views a person turns a model to: (name, yaw, pitch) in degrees, glTF axes (Y up, front facing +Z).
MODEL_VIEWS = (("front", 0, 0), ("back", 180, 0), ("side", 90, 0), ("three-quarter back", 145, 20))


def model_views(path: Path, out_dir: Path, size: int = 1024) -> list[Path]:
    """A 3D model rendered from MODEL_VIEWS, flat-shaded, each fitted to the frame: one PNG per view. Software
    rendering with numpy and Pillow, so no 3D application is needed on the grading PC."""
    import numpy as np
    from PIL import Image

    tris, colours = _glb_triangles(path)
    tris = tris - (tris.reshape(-1, 3).min(0) + tris.reshape(-1, 3).max(0)) / 2
    light = np.array([0.4, 0.6, 0.7]) / np.linalg.norm([0.4, 0.6, 0.7])
    out = []
    for n, (name, yaw, pitch) in enumerate(MODEL_VIEWS, start=1):
        a, b = np.radians(yaw), np.radians(pitch)
        turn = np.array([[np.cos(a), 0, -np.sin(a)], [0, 1, 0], [np.sin(a), 0, np.cos(a)]])
        tilt = np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])
        view = tris @ (tilt @ turn).T  # camera looks down -Z
        flat = view.reshape(-1, 3)
        scale = 0.85 * size / max(np.ptp(flat[:, 0]), np.ptp(flat[:, 1]), 1e-9)
        normals = np.cross(view[:, 1] - view[:, 0], view[:, 2] - view[:, 0])
        lengths = np.linalg.norm(normals, axis=1)
        keep = lengths > 0
        shade = 0.35 + 0.65 * np.abs((normals[keep] / lengths[keep, None]) @ (tilt @ turn @ light))
        pixels = np.full((size, size, 3), 236, np.uint8)
        depth = np.full((size, size), -np.inf)
        rgb = (np.clip(colours[keep] * shade[:, None], 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)  # linear to sRGB
        for tri, c in zip(view[keep], rgb):  # a depth buffer: the nearest surface wins at every pixel
            x, y = size / 2 + tri[:, 0] * scale, size / 2 - tri[:, 1] * scale
            x0, x1 = max(int(x.min()), 0), min(int(np.ceil(x.max())) + 1, size)
            y0, y1 = max(int(y.min()), 0), min(int(np.ceil(y.max())) + 1, size)
            if x0 >= x1 or y0 >= y1:
                continue
            px, py = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
            area = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
            if abs(area) < 1e-12:
                continue
            w0 = ((x[1] - px) * (y[2] - py) - (x[2] - px) * (y[1] - py)) / area
            w1 = ((x[2] - px) * (y[0] - py) - (x[0] - px) * (y[2] - py)) / area
            w2 = 1 - w0 - w1
            inside = (w0 >= 0) & (w1 >= 0) & (w2 >= 0)
            z = w0 * tri[0, 2] + w1 * tri[1, 2] + w2 * tri[2, 2]
            near = inside & (z > depth[y0:y1, x0:x1])
            depth[y0:y1, x0:x1][near] = z[near]
            pixels[y0:y1, x0:x1][near] = c
        dest = out_dir / f"{path.stem}-v{n:02d}-{name.replace(' ', '-')}.png"
        Image.fromarray(pixels).save(dest)
        out.append(dest)
    return out


def render(path: Path, out_dir: Path, backend: str = "auto", dpi: int = 110) -> list[Path]:
    """PNG files, one per slide or page (or per view of a 3D model), written to *out_dir* in order."""
    path = Path(path)
    if not path.is_file():
        raise RenderError(f"{path} does not exist")
    out_dir.mkdir(parents=True, exist_ok=True)
    suffix = path.suffix.lower()
    if suffix in MODELS:
        return model_views(path, out_dir)
    if suffix in IMAGES:
        dest = out_dir / f"{path.stem}-p01{suffix}"
        shutil.copyfile(path, dest)
        return [dest]
    with tempfile.TemporaryDirectory(prefix="kw-render-") as tmp:
        work = Path(tmp)
        copy = work / ("src" + suffix)
        shutil.copyfile(path, copy)
        pdf = to_pdf(copy, work, backend)
        return pdf_to_pngs(pdf, out_dir, path.stem, dpi)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("file", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--backend", choices=("auto", "office", "libreoffice"), default="auto")
    ap.add_argument("--dpi", type=int, default=110)
    args = ap.parse_args(argv)
    try:
        for p in render(args.file, args.out_dir, args.backend, args.dpi):
            print(p)
    except RenderError as e:
        sys.exit(f"ERROR: {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
