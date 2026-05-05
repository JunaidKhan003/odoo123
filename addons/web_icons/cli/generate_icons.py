# Part of Odoo. See LICENSE file for full copyright and licensing details.
"""CLI command: odoo-bin generate_icons

Generates two Material Symbols WOFF2 fonts (outlined + sharp) mapped to Unicode
Private Use Area (PUA) code points, together with SCSS files that wire each
icon name to its code point via ``[data-icon="name"]::before { content: "\\EXXXX"; }``.

Each font contains **two static glyphs per icon**:

* **Outlined** (FILL=0): PUA code points starting at U+E000.
* **Filled** (FILL=1):   PUA code points starting at U+E000 + N (where N = number
  of icons in the wishlist).

Both sets are embedded in a single WOFF2 that has **no variable-font axes** —
the FILL axis is eliminated by instantiating the source variable font at each
end of its range and baking the resulting shapes into separate glyphs.  This
makes fill toggling a pure CSS concern::

    <span class="oi oi-filled" data-icon="favorite"></span>

    [data-icon="favorite"]::before        { content: "\\E06D"; }  /* outlined */
    [data-icon="favorite"].oi-filled::before { content: "\\E199"; }  /* filled   */

Only the icons listed in ``static/src/data/icons_wishlist.json`` are included.

Result: ~20 kb per font variant (outlined + filled glyphs, static, no FILL axis).

Usage
-----
::

    python odoo-bin --addons-path=addons generate_icons
    python odoo-bin --addons-path=addons generate_icons --dry-run
    python odoo-bin --addons-path=addons generate_icons \\
        [--wishlist /custom/wishlist.json]

Dependencies
------------
::

    pip install fonttools brotli
"""

import json
import logging
import sys
from io import BytesIO
from pathlib import Path

from odoo.cli import Command
from odoo.modules import get_module_path

_logger = logging.getLogger(__name__)

PUA_OUTLINED_START = 0xE000   # U+E000 + i  → outlined glyph for icon i
# PUA_FILLED_START  = PUA_OUTLINED_START + N  (computed at runtime from wishlist size)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_wishlist(path: Path) -> list[str]:
    with path.open(encoding='utf-8') as fh:
        data = json.load(fh)
    if isinstance(data, list):
        return [str(n) for n in data]
    if isinstance(data, dict) and 'icons' in data:
        return [str(n) for n in data['icons']]
    raise ValueError(f"Unexpected wishlist format in {path}.")


def _real_subtables(lookup):
    """Yield (lookup_type, subtable) unwrapping type-7 Extension lookups."""
    if lookup.LookupType == 7:
        for sub in lookup.SubTable:
            yield sub.ExtSubTable.LookupType, sub.ExtSubTable
    else:
        for sub in lookup.SubTable:
            yield lookup.LookupType, sub


def _apply_liga(sub, seq: list) -> list:
    if not seq or not hasattr(sub, 'ligatures') or seq[0] not in sub.ligatures:
        return seq
    for lig in sub.ligatures[seq[0]]:
        comp = list(lig.Component)
        if seq[1:1 + len(comp)] == comp:
            return [lig.LigGlyph] + list(seq[1 + len(comp):])
    return seq


def _resolve_icons(font, icon_names: list[str]) -> dict[str, str]:
    """Return {icon_name: glyph_name} by tracing each name through GSUB."""
    gsub = font['GSUB'].table
    cmap = font.getBestCmap()
    results = {}
    for name in icon_names:
        seq = [cmap.get(ord(c)) for c in name.replace('-', '_')]
        if None in seq:
            continue
        for lookup in gsub.LookupList.Lookup:
            changed = True
            while changed:
                changed = False
                for ltype, sub in _real_subtables(lookup):
                    if ltype == 1:
                        new = [(sub.mapping.get(g, g) if hasattr(sub, 'mapping') else g) for g in seq]
                        if new != seq:
                            seq = new; changed = True
                    elif ltype == 4:
                        new, i = [], 0
                        while i < len(seq):
                            r = _apply_liga(sub, seq[i:])
                            if r != seq[i:]:
                                new.extend(r); i = len(seq); changed = True
                            else:
                                new.append(seq[i]); i += 1
                        seq = new
        if len(seq) == 1:
            results[name] = seq[0]
    return results


def _build_pua_font(
    src_path: Path,
    dst_path: Path,
    icon_to_glyph: dict[str, str],
    resolved: list[str],
) -> int:
    """Build a static PUA-mapped WOFF2 with outlined AND filled glyphs.

    For N icons:

    * U+E000 … U+E000+N-1   → outlined glyphs  (source font at FILL=0)
    * U+E000+N … U+E000+2N-1 → filled glyphs   (source font at FILL=1)

    The FILL variation axis is eliminated: each fill state is baked into its
    own static glyph, so no ``font-variation-settings`` CSS is required.
    """
    try:
        from fontTools.ttLib import TTFont
        from fontTools import subset as ft_subset
        from fontTools.varLib import instancer as vl_instancer
    except ImportError as exc:
        raise SystemExit(
            "fontTools is required but not installed.\n"
            "Install it with:  pip install fonttools brotli"
        ) from exc

    N = len(resolved)
    PUA_FILLED_START = PUA_OUTLINED_START + N

    # ── 1. Instantiate the source font at FILL=0 (outlined) ─────────────────
    font0 = TTFont(str(src_path), recalcBBoxes=False, recalcTimestamp=False)
    vl_instancer.instantiateVariableFont(font0, {'FILL': 0}, inplace=True)

    # ── 2. Instantiate the source font at FILL=1 (filled) ───────────────────
    font1 = TTFont(str(src_path), recalcBBoxes=False, recalcTimestamp=False)
    vl_instancer.instantiateVariableFont(font1, {'FILL': 1}, inplace=True)

    # ── 3. Copy filled glyphs into the outlined font under new names ─────────
    glyf0  = font0['glyf']
    glyf1  = font1['glyf']
    hmtx0  = font0['hmtx']
    hmtx1  = font1['hmtx']
    filled_names = []
    for name in resolved:
        g       = icon_to_glyph[name]
        g_f     = g + '_f'
        glyf0[g_f]          = glyf1[g]
        hmtx0.metrics[g_f]  = hmtx1.metrics[g]
        filled_names.append(g_f)

    font0.setGlyphOrder(font0.getGlyphOrder() + filled_names)
    font0['maxp'].numGlyphs = len(font0.getGlyphOrder())

    # ── 4. Add PUA cmap entries for both fill states ─────────────────────────
    for table in font0['cmap'].tables:
        if table.isUnicode():
            for i, name in enumerate(resolved):
                g   = icon_to_glyph[name]
                g_f = g + '_f'
                table.cmap[PUA_OUTLINED_START + i] = g    # outlined
                table.cmap[PUA_FILLED_START   + i] = g_f  # filled

    # ── 5. Save modified font to buffer then subset to PUA range only ────────
    buf = BytesIO()
    font0.save(buf)
    buf.seek(0)

    all_pua = list(range(PUA_OUTLINED_START, PUA_OUTLINED_START + N)) + \
              list(range(PUA_FILLED_START,   PUA_FILLED_START   + N))

    opts = ft_subset.Options()
    opts.flavor          = 'woff2'
    opts.layout_features = []   # no GSUB needed for direct cmap access
    opts.hinting         = False
    opts.desubroutinize  = True
    opts.name_IDs        = [1, 2, 4]
    opts.drop_tables     = ['DSIG', 'GPOS', 'kern', 'GSUB']

    font2 = ft_subset.load_font(buf, opts)
    subsetter = ft_subset.Subsetter(options=opts)
    subsetter.populate(unicodes=all_pua)
    subsetter.subset(font2)

    dst_path.parent.mkdir(parents=True, exist_ok=True)
    font2.save(str(dst_path))
    return dst_path.stat().st_size


def _write_scss(scss_path: Path, resolved: list[str]) -> None:
    """Write ``icons_pua.scss`` with outlined + .oi-filled rules per icon."""
    N = len(resolved)
    lines = [
        "// Generated by `odoo-bin generate_icons` — do not edit manually.",
        "// For each icon: default ::before = outlined glyph,",
        "//                .oi-filled::before = filled glyph.",
        "//",
        "// Usage:",
        "//   <span data-icon=\"favorite\"></span>              → outlined",
        "//   <span class=\"oi-filled\" data-icon=\"favorite\"></span> → filled",
        "",
    ]
    for i, name in enumerate(resolved):
        cp_out  = PUA_OUTLINED_START + i
        cp_fill = PUA_OUTLINED_START + N + i
        lines.append(
            f'[data-icon="{name}"]::before {{ content: "\\{cp_out:04X}"; }}'
        )
        lines.append(
            f'[data-icon="{name}"].oi-filled::before {{ content: "\\{cp_fill:04X}"; }}'
        )
    scss_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def _write_scss_variables(scss_path: Path, resolved: list[str]) -> None:
    """Write ``_icons_variables.scss`` — SCSS map + ``$icon-*`` variables."""
    N = len(resolved)
    lines = [
        "// Generated by `odoo-bin generate_icons` — do not edit manually.",
        "",
        "// SCSS map for the icon-content() mixin in icons.scss — outlined glyphs.",
        "$icon-pua-map: (",
    ]
    for i, name in enumerate(resolved):
        cp = PUA_OUTLINED_START + i
        lines.append(f'  "{name}": "\\{cp:04X}",')
    lines += [") !default;", ""]

    lines += [
        "// SCSS map for icon-content($name, $filled: true) — filled glyphs.",
        "$icon-pua-map-filled: (",
    ]
    for i, name in enumerate(resolved):
        cpf = PUA_OUTLINED_START + N + i
        lines.append(f'  "{name}": "\\{cpf:04X}",')
    lines += [") !default;", ""]

    lines += [
        "// Individual SCSS variables (underscores → hyphens).",
        "// Use for inline SCSS:  content: $icon-arrow-drop-down;",
    ]
    for i, name in enumerate(resolved):
        cp  = PUA_OUTLINED_START + i
        cpf = PUA_OUTLINED_START + N + i
        var = name.replace("_", "-")
        lines.append(f'$icon-{var}: "\\{cp:04X}" !default;')
        lines.append(f'$icon-{var}-filled: "\\{cpf:04X}" !default;')
    scss_path.write_text('\n'.join(lines) + '\n', encoding='utf-8')


def _write_json_map(json_path: Path, resolved: list[str]) -> None:
    """Write ``icons_pua_map.json`` for JS consumers."""
    N = len(resolved)
    mapping = {
        name: {
            "outlined": chr(PUA_OUTLINED_START + i),
            "filled":   chr(PUA_OUTLINED_START + N + i),
        }
        for i, name in enumerate(resolved)
    }
    json_path.write_text(
        json.dumps(mapping, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8',
    )


# ---------------------------------------------------------------------------
# Command
# ---------------------------------------------------------------------------

class Generateicons(Command):
    """Generate static PUA-mapped Material Symbols fonts for the web_icons module.

    Produces per font variant (outlined / sharp):

    * ``static/src/fonts/ms_pua_outlined.woff2`` / ``ms_pua_sharp.woff2``
    * ``static/src/_icons_variables.scss``  — SCSS map + ``$icon-*`` variables
    * ``static/src/icons_pua.scss``         — ``[data-icon]::before`` rules
    * ``static/src/data/icons_pua_map.json``

    Run once after cloning, and again whenever the wishlist changes::

        python odoo-bin --addons-path=addons generate_icons
    """

    name = 'generate_icons'

    def run(self, cmdargs: list[str]) -> None:
        self.parser.add_argument('--wishlist', default=None, metavar='PATH')
        self.parser.add_argument('--dry-run', action='store_true')
        args = self.parser.parse_args(cmdargs)

        module_path = Path(get_module_path('web_icons', display_warning=False) or '')
        if not module_path.exists():
            sys.exit("Could not locate the 'web_icons' module.")

        ms_dir     = module_path / 'static' / 'src' / 'materialsymbols'
        fonts_dir  = module_path / 'static' / 'src' / 'fonts'
        static_dir = module_path / 'static' / 'src'

        font_outlined = ms_dir / 'MaterialSymbolsOutlined_wgth-400_opsz-24.woff2'
        font_sharp    = ms_dir / 'MaterialSymbolsSharp_wgth-400_opsz-24.woff2'
        for p in (font_outlined, font_sharp):
            if not p.is_file():
                sys.exit(f"Source font not found: {p}")

        wishlist_path = (
            Path(args.wishlist) if args.wishlist
            else module_path / 'static' / 'src' / 'data' / 'icons_wishlist.json'
        )
        if not wishlist_path.is_file():
            sys.exit(f"Wishlist not found: {wishlist_path}")

        wishlist = _load_wishlist(wishlist_path)

        if args.dry_run:
            print(f"Dry-run — {len(wishlist)} icons:")  # noqa: T201
            for n in sorted(wishlist):
                print(f"  {n}")  # noqa: T201
            return

        try:
            from fontTools.ttLib import TTFont
        except ImportError as exc:
            raise SystemExit("fontTools is required.  pip install fonttools brotli") from exc

        _logger.info("Tracing GSUB for outlined font …")
        src_o = TTFont(str(font_outlined), recalcBBoxes=False, recalcTimestamp=False)
        glyph_o = _resolve_icons(src_o, wishlist)

        _logger.info("Tracing GSUB for sharp font …")
        src_s = TTFont(str(font_sharp), recalcBBoxes=False, recalcTimestamp=False)
        glyph_s = _resolve_icons(src_s, wishlist)

        resolved = sorted(n for n in wishlist if n in glyph_o and n in glyph_s)
        if not resolved:
            sys.exit("No icons resolved in GSUB.  Check the wishlist.")
        skipped = [n for n in wishlist if n not in resolved]
        if skipped:
            _logger.warning("%d icons skipped (not found in GSUB): %s", len(skipped), skipped)

        _logger.info("Building outlined PUA font (%d icons, 2 glyphs each) …", len(resolved))
        s1 = _build_pua_font(font_outlined, fonts_dir / 'ms_pua_outlined.woff2', glyph_o, resolved)

        _logger.info("Building sharp PUA font …")
        s2 = _build_pua_font(font_sharp, fonts_dir / 'ms_pua_sharp.woff2', glyph_s, resolved)

        _write_scss_variables(static_dir / '_icons_variables.scss', resolved)
        _write_scss(static_dir / 'icons_pua.scss', resolved)
        _write_json_map(static_dir / 'data' / 'icons_pua_map.json', resolved)

        print(  # noqa: T201
            f"\n✓  Generated PUA fonts ({len(resolved)} icons × 2 fill states)\n"
            f"   outlined  → {fonts_dir / 'ms_pua_outlined.woff2'} ({s1 // 1024} kb)\n"
            f"   sharp     → {fonts_dir / 'ms_pua_sharp.woff2'} ({s2 // 1024} kb)\n"
            f"   variables → {static_dir / '_icons_variables.scss'}\n"
            f"   scss      → {static_dir / 'icons_pua.scss'}\n"
            f"   map       → {static_dir / 'data' / 'icons_pua_map.json'}\n"
        )
