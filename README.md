# Fix Track Numbers

A complete Picard 3 port of Jonathan Bradley Whited's **Fix Track Numbers**
0.2.1 plugin, for MusicBrainz Picard 3.0 (targeted and API-checked against 3.0.6).

## Installation

In Picard, open Preferences / Options > Plugins > Install Plugin. Use the
**URL** tab for a published Git repository, or **Local** for the folder
containing MANIFEST.toml and __init__.py. Choose the desired release tag
when using a versioned Git repository. Enable the plugin.

## Usage

Cluster files in Picard and right-click a cluster. Choose one of:

- **Plugins > Fix track numbers using sequence** — number files in the
  cluster's existing file-list sequence, starting again at 1 per cluster.
- **Plugins > Fix track numbers using titles** — number files by the two
  numeric components in titles separated by a dash. The original
  method removes other characters and compares the two numbers numerically.

For example:

| Title | New track number |
|---|---:|
| Unit 1 - Lesson 1 | 1 |
| Unit 1 - Lesson 2 | 2 |
| Unit 2 - Lesson 10 | 4 |
| Unit 2 - Lesson 1 | 3 |

Titles mode expects unique titles in the documented numeric pattern.
Unparseable titles are left alone, and duplicates may receive the same
number, as in the original. Review the proposed numbers before saving.

Only the in-memory tracknumber value is staged on each file. Neither
action invokes Save, renames files, moves files, or invokes any external
service. Other Picard saving preferences take effect only if the user
subsequently saves.

## Development and validation

`python3 -B -m unittest discover -s tests -v`

The 15 offline tests exercise synthetic metadata and plugin action
registration. An additional local regression comparison against the original
0.2.1 plugin matched both callbacks in 480 synthetic cases. The repository owner subsequently confirmed successful local installation and functional testing in the Picard 3.0.6 GUI on macOS.
The local Picard 3.0.6 bundled API was checked for the Cluster, BaseAction,
register_cluster_action, and File.update interfaces required by the port.

## License and attribution

Original plugin © 2017 Jonathan Bradley Whited. This adapted version is
licensed under GPL-3.0-or-later, as with the original. See LICENSE.
Original source:
https://github.com/metabrainz/picard-plugins/tree/2.0/plugins/fix_tracknums

This is an independent port; it is not an official MusicBrainz release.

## AI assistance

The Picard 3 adaptation and automated tests were prepared with assistance from ChatGPT. The original plugin's author and GPL license are retained. The repository owner personally tested the local plugin in Picard 3.0.6. The port has not been reviewed or endorsed by the MusicBrainz Picard maintainers.

