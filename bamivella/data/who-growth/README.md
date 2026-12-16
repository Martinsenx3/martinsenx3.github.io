# WHO growth reference data for Bamivella

`growth.json` holds the L, M and S parameters of the **WHO Child Growth Standards (2006)** for weight-for-age, length/height-for-age and head-circumference-for-age, boys and girls, month 0 to 60.

- **Source:** WHO's R package `anthro`, © World Health Organization, licensed under the GNU General Public License v3.0 (`LICENSE.md`): https://github.com/WorldHealthOrganization/anthro (data-raw/growthstandards, commit b776d8a12b1c97369c748b561159fd2ec4f4db58).
- **Changes (MJMM Invest AS, 16 December 2026):** the daily tables were linearly interpolated at day = month × 30.4375 (the method behind WHO's monthly tables) and written as JSON by `build_growth.py` (a copy is in this folder). The values were checked against WHO's monthly tables.
- **Use:** the Bamivella app downloads this file to draw reference bands behind a child's own measurements. It is distributed separately from the app, under GPL-3.0, and anyone may copy, change and share it under that licence.

Not created or endorsed by the World Health Organization.
