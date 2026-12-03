# sdocx-checklist

Experimental, offline Python CLI for generating Samsung Notes `.sdocx` files with native interactive checklist entries from plain text. No third-party dependencies. Requires Python 3.10+.

## Setup

Export a dedicated test note from Samsung Notes on Android: title `Test`, three native checkbox entries `Apfel`, `Banane`, `Birne`, in that order; check `Banane`. The tested app export moves Banane to the first position in stored text. Save as `template.sdocx` beside the script. Only the exact binary layout observed in this test is supported; other app versions may be rejected.

## Usage

```sh
python generate.py example.txt checklist.sdocx --template template.sdocx --title "Shopping list"
```

Input is UTF-8 text, one item per line. Blank lines are ignored. All generated entries are unchecked. Output must not already exist. Open the resulting file in Samsung Notes.

## Implementation

The writer clones paragraph formatting records, adjusts UTF-16LE text lengths and nested size fields, recomputes the SHA-256 digest in `note.note` and `pageIdInfo.dat`, restores original ZIP flags and attributes and preserves the Samsung-specific trailer after the ZIP end record.

## Validation and limitations

The original 40-item generated file was successfully imported by the user. The CLI reproduced that file byte for byte in the development environment. The included test command checks archive integrity and checksums for new inputs; it cannot test Samsung Notes itself. New titles, item counts, Unicode supplementary characters and other device/app versions have not all been tested in the app. This is a template patcher, not a general SDOCX serializer. Internal identifiers, timestamps, and other metadata are inherited from the template; import several generated notes cautiously and keep backups. Do not publish personal templates or generated notes. The original fixture is deliberately not included. No Samsung SDK or binaries are distributed. Unofficial, not affiliated with Samsung.

```sh
python -m unittest -v
```

With `template.sdocx` present, integration tests run; otherwise they skip.
