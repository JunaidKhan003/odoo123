# Part of Odoo. See LICENSE file for full copyright and licensing details.
"""CLI command: odoo-bin generate_icons

Generates two lightweight, subsetted Material Symbols WOFF2 fonts that contain
**only** the glyphs listed in the web_icons module's
``static/src/data/icons_wishlist.json`` file:

* ``ms_subset_outlined.woff2``  — used in the backend and as the default on
  the frontend (Outlined / Rounded style).
* ``ms_subset_sharp.woff2``     — used on the frontend when the user selects
  the Sharp style via the website editor.

Material Symbols is a ligature-based font: each icon is identified by a text
string (e.g. ``"home"``, ``"search"``) that the GSUB table maps to the
correct glyph via ligature substitution.  fontTools is told to keep exactly
the glyphs and substitution rules needed for those strings — no external
codepoints file is required.

Both source fonts are bundled inside the ``web_icons`` module, so no external
downloads are necessary.

Variation axes
--------------
The bundled source fonts (``MaterialSymbols*_wgth-400_opsz-24.woff2``) are
already pre-instantiated static instances at ``wght=400``, ``opsz=24``.
``GRAD`` is not present in these files.  The **only** remaining variation axis
is ``FILL`` (0 = outlined / empty, 1 = filled / solid), which is preserved so
that ``font-variation-settings: "FILL" var(--o-mi-fill, 0)`` continues to
work for interactive icon states (e.g. active toggles, favourites).

Usage
-----
::

    python odoo-bin --addons-path=addons generate_icons
    python odoo-bin --addons-path=addons generate_icons --dry-run
    python odoo-bin --addons-path=addons generate_icons \\
        [--wishlist /custom/wishlist.json] \\
        [--output-outlined /custom/ms_subset_outlined.woff2] \\
        [--output-sharp    /custom/ms_subset_sharp.woff2]

Arguments
---------
--wishlist          (optional) Path to an alternative wishlist JSON file.
                    Defaults to ``static/src/data/icons_wishlist.json`` inside
                    the ``web_icons`` module.

--output-outlined   (optional) Destination path for the outlined subset.
                    Defaults to ``static/src/fonts/ms_subset_outlined.woff2``
                    inside the ``web_icons`` module.

--output-sharp      (optional) Destination path for the sharp subset.
                    Defaults to ``static/src/fonts/ms_subset_sharp.woff2``
                    inside the ``web_icons`` module.

--dry-run           Print the icon names that would be included without
                    writing any file.

Dependencies
------------
::

    pip install fonttools brotli

``brotli`` is optional but strongly recommended — without it fontTools falls
back to a slower zlib compressor for WOFF2.
"""

import json
import logging
import sys
from pathlib import Path

from odoo.cli import Command
from odoo.modules import get_module_path

_logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _load_wishlist(path: Path) -> list[str]:
    """Return the list of icon names from a wishlist JSON file."""
    with path.open(encoding='utf-8') as fh:
        data = json.load(fh)
    if isinstance(data, list):
        return [str(name) for name in data]
    if isinstance(data, dict) and 'icons' in data:
        return [str(name) for name in data['icons']]
    raise ValueError(
        f"Unexpected wishlist format in {path}. "
        "Expected either a JSON array or an object with an 'icons' key."
    )


def _subset_font(
    font_path: Path,
    output_path: Path,
    icon_names: list[str],
) -> None:
    """Use *fontTools* to subset a ligature-based font and save a WOFF2 file.

    Material Symbols renders icons via OpenType GSUB ligature substitution:
    the string ``"home"`` triggers a ligature rule that maps the character
    sequence h-o-m-e to the home glyph.  Passing the icon name strings as
    ``text`` tells fontTools to traverse those ligature rules and retain
    exactly the glyphs and substitution rules needed for the requested icons.

    The source fonts are pre-instantiated at ``wght=400`` / ``opsz=24``.
    The only remaining variation axis is ``FILL`` (0–1), which is preserved
    for interactive icon states.
    """
    try:
        from fontTools import subset as ft_subset
    except ImportError as exc:
        raise SystemExit(
            "fontTools is required but not installed.\n"
            "Install it with:  pip install fonttools brotli"
        ) from exc

    options = ft_subset.Options()
    options.flavor = 'woff2'
    # Preserve ALL OpenType layout features (in particular the liga/GSUB
    # ligature rules that make Material Symbols work).
    options.layout_features = ['*']
    # Size-reduction options safe for icon fonts rendered on screen:
    options.hinting = False          # strip TrueType hinting (not needed for screen icons)
    options.desubroutinize = True    # flatten CFF subroutines (harmless on TrueType)
    # Keep only the name table entries the browser needs.
    options.name_IDs = [1, 2, 4]    # family name, subfamily, full name
    # Drop tables that serve no purpose in an icon font.
    options.drop_tables = ['DSIG', 'GPOS', 'kern']

    _logger.info("Loading source font: %s", font_path)
    font = ft_subset.load_font(str(font_path), options)

    subsetter = ft_subset.Subsetter(options=options)
    # Join all icon names with a space so every character that appears in any
    # name is included; fontTools follows GSUB rules to also keep the ligature
    # target glyphs and the rules themselves.
    subsetter.populate(text=' '.join(icon_names))
    subsetter.subset(font)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    font.save(str(output_path))
    _logger.info(
        "Saved subsetted font (%d icons, %d bytes) → %s",
        len(icon_names), output_path.stat().st_size, output_path,
    )


# ---------------------------------------------------------------------------
# Command
# ---------------------------------------------------------------------------

class Generateicons(Command):
    """Generate subsetted Material Symbols WOFF2 fonts for the web_icons module.

    Reads the icon wishlist from
    ``web_icons/static/src/data/icons_wishlist.json`` and uses fontTools to
    produce two lean WOFF2 fonts (preserving only the glyphs and ligature
    rules needed for the listed icons):

    * ``web_icons/static/src/fonts/ms_subset_outlined.woff2``
    * ``web_icons/static/src/fonts/ms_subset_sharp.woff2``

    Example::

        python odoo-bin --addons-path=addons generate_icons
        python odoo-bin --addons-path=addons generate_icons --dry-run
    """

    name = 'generate_icons'

    def run(self, cmdargs: list[str]) -> None:
        # ── Argument parsing ─────────────────────────────────────────────────
        self.parser.add_argument(
            '--wishlist',
            default=None,
            metavar='PATH',
            help="Path to a custom wishlist JSON file. "
                 "Defaults to static/src/data/icons_wishlist.json inside the "
                 "web_icons module.",
        )
        self.parser.add_argument(
            '--output-outlined',
            default=None,
            metavar='PATH',
            dest='output_outlined',
            help="Destination path for the outlined subset WOFF2. "
                 "Defaults to static/src/fonts/ms_subset_outlined.woff2 inside "
                 "the web_icons module.",
        )
        self.parser.add_argument(
            '--output-sharp',
            default=None,
            metavar='PATH',
            dest='output_sharp',
            help="Destination path for the sharp subset WOFF2. "
                 "Defaults to static/src/fonts/ms_subset_sharp.woff2 inside "
                 "the web_icons module.",
        )
        self.parser.add_argument(
            '--dry-run',
            action='store_true',
            help="Print the icon names that would be included without writing any file.",
        )

        args = self.parser.parse_args(cmdargs)

        # ── Locate the web_icons module ──────────────────────────────────────
        module_path = Path(get_module_path('web_icons', display_warning=False) or '')
        if not module_path.exists():
            sys.exit(
                "Could not locate the 'web_icons' module. "
                "Make sure it is on the addons path."
            )

        ms_dir = module_path / 'static' / 'src' / 'materialsymbols'

        # ── Source fonts (bundled inside web_icons) ──────────────────────────
        font_outlined = ms_dir / 'MaterialSymbolsOutlined_wgth-400_opsz-24.woff2'
        font_sharp = ms_dir / 'MaterialSymbolsSharp_wgth-400_opsz-24.woff2'
        for font_path in (font_outlined, font_sharp):
            if not font_path.is_file():
                sys.exit(
                    f"Source font not found: {font_path}\n"
                    "Make sure the materialsymbols assets are present inside "
                    "the web_icons module."
                )

        # ── Resolve wishlist path ────────────────────────────────────────────
        wishlist_path = (
            Path(args.wishlist)
            if args.wishlist
            else module_path / 'static' / 'src' / 'data' / 'icons_wishlist.json'
        )
        if not wishlist_path.is_file():
            sys.exit(f"Wishlist file not found: {wishlist_path}")

        # ── Resolve output paths ─────────────────────────────────────────────
        fonts_dir = module_path / 'static' / 'src' / 'fonts'
        output_outlined = Path(args.output_outlined) if args.output_outlined else fonts_dir / 'ms_subset_outlined.woff2'
        output_sharp = Path(args.output_sharp) if args.output_sharp else fonts_dir / 'ms_subset_sharp.woff2'

        # ── Load wishlist ────────────────────────────────────────────────────
        _logger.info("Loading wishlist: %s", wishlist_path)
        wishlist = _load_wishlist(wishlist_path)
        _logger.info("  → %d icons in wishlist", len(wishlist))

        if args.dry_run:
            print(f"Dry-run — {len(wishlist)} icons would be included:")  # noqa: T201
            for name in sorted(wishlist):
                print(f"  {name}")  # noqa: T201
            print(f"\nWould generate:")  # noqa: T201
            print(f"  outlined → {output_outlined}")  # noqa: T201
            print(f"  sharp    → {output_sharp}")  # noqa: T201
            return

        # ── Generate both subsetted fonts ────────────────────────────────────
        _subset_font(font_outlined, output_outlined, wishlist)
        _subset_font(font_sharp, output_sharp, wishlist)

        print(  # noqa: T201
            f"\n✓  Generated subsetted fonts ({len(wishlist)} icons each)\n"
            f"   outlined → {output_outlined} ({output_outlined.stat().st_size // 1024} kb)\n"
            f"   sharp    → {output_sharp} ({output_sharp.stat().st_size // 1024} kb)\n"
        )
