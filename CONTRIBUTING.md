# Contributing to icslint

## Refreshing the Windows Timezone Name List (Rule T03)

Rule T03 uses a pinned list of Windows timezone names to issue a warning when a timezone identifier in an iCalendar file uses a Windows timezone name (such as `Eastern Standard Time`) but no corresponding `VTIMEZONE` component defines it in the file.

### Refresh Procedure

To update the pinned list of Windows timezone names:

1. **Locate the source file**: Obtain the Unicode CLDR `common/supplemental/windowsZones.xml` file from the official Unicode CLDR release (the pinned list was originally taken from CLDR 46).
2. **Extract the entries**: Extract the exact `mapZone` entries where `territory="001"` only. Do not include entries for other territories or other mapping files.
3. **Locate the pinned list**: Open `icslint/core.py`, where the pinned Windows timezone names set and its pin date live.
4. **Update the list and pin date**: Replace the existing entries in the pinned set with the newly extracted `type` attributes from the `territory="001"` `mapZone` elements, and update the pin date comment in `icslint/core.py` to the refresh date.

### Important Design Principles

- **Offline Operation**: The list is **never** fetched at run time. The tool works fully offline with zero dependencies. Refreshing is strictly a manual, reviewed change, never a network call.
- **Worked Example**: If a future CLDR release adds a new timezone name—for example, `Example Standard Time`—the change consists of:
  - Adding one new entry (`"Example Standard Time"`) to the pinned set in `icslint/core.py`.
  - Updating the pin date comment in `icslint/core.py` to the date of the refresh.
  - Making no other code changes.
  - A TZID using `Example Standard Time` with no `VTIMEZONE` will then correctly trigger the Windows-name wording of the T03 warning, while the same name defined by an in-file `VTIMEZONE` will remain silent.
