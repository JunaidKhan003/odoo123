# web_icons — Tooling

This directory contains helper files for the MDI font subsetting workflow.

## Files

| File | Purpose |
|---|---|
| `mdi_codepoints_sample.json` | Sample codepoint map for the icons listed in the wishlist. Use this for quick testing. For production use the full `meta.json` from the MaterialDesign repository. |

## Obtaining the full codepoint map

Download the official `meta.json` file from the Material Design Icons project:

```bash
curl -o mdi-meta.json \
  https://raw.githubusercontent.com/Templarian/MaterialDesign/master/meta.json
```

This file maps every MDI icon name to its Unicode code-point and is required
by the `generate_mdi` command.

## Quick start

1. **Install Python dependencies**

   ```bash
   pip install fonttools brotli
   ```

2. **Download the MDI font**

   Visit https://materialdesignicons.com or the npm package:

   ```bash
   npm pack @mdi/font
   tar -xf mdi-font-*.tgz package/fonts/materialdesignicons-webfont.ttf
   ```

3. **Run the subsetting command**

   ```bash
   python odoo-bin \
       --addons-path=addons \
       generate_mdi \
       --font ./materialdesignicons-webfont.ttf \
       --mapping ./mdi-meta.json
   ```

   This writes `web_icons/static/src/fonts/mdi_subset.woff2`.

4. **Verify** the output directory:

   ```
   web_icons/static/src/fonts/mdi_subset.woff2
   ```

## Expanding the icon set

Edit `data/mdi_icons_wishlist.json` and add the MDI name of the new icon, then
re-run the `generate_mdi` command.  Icon names are listed at
https://pictogrammers.com/library/mdi/.

