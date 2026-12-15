# Authorship, provenance and third-party notices

## Project material

The five stories, scene compositions, procedural environments, animation schedules,
musical themes and synthesized sound effects were authored for this project.
`tools/audio.py` generates all score and Foley samples from numerical oscillators,
envelopes and deterministic noise. It does not use downloaded songs, reference
audio, voice recordings, voice models, AI image generation or AI video generation.

Reference videos remain private analysis inputs. Their pixels, soundtracks, logos
and downloadable media are not included in this public source repository.

Technical reference for stable two-bone IK, world-space foot contacts and the
Blender planar mesh/color rendering approach comes from the user's authorized
repository `lufyffq/T-m-t-i-nguy-n-x-n`, commit
`7930ed1827ba420443e004462ff016e3092ea122`, specifically `src/ep17.py`,
`src/ep17_geometry.py` and `tools/ep17_blender.py`. These are technical references;
the five-film project does not import the prior episode's story, music or media.

## Rendering and processing dependencies

Blender, FFmpeg, Python, NumPy and Pillow are installed from the Ubuntu runner's
packages. Their executables and package source are not bundled in project
deliverables. GitHub Actions dependencies are referenced by immutable commit SHA.
Actual Blender/Python versions, source hashes and run identity are recorded in
render receipts. Tools retain their respective upstream licenses.

## DejaVu Sans typography

Native Blender text and inspection-sheet labels may use the DejaVu Sans font
installed by the `fonts-dejavu-core` package. Source:
https://dejavu-fonts.github.io/

The following upstream font notice is reproduced from the installed package's
`/usr/share/doc/fonts-dejavu-core/copyright`. DejaVu changes are in the public
domain. The underlying Bitstream Vera permission and conditions are preserved
below so editable files that pack the unmodified typeface retain its notice.

Copyright (c) 2003 by Bitstream, Inc. All Rights Reserved.
Bitstream Vera is a trademark of Bitstream, Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of the fonts accompanying this license ("Fonts") and associated
documentation files (the "Font Software"), to reproduce and distribute the
Font Software, including without limitation the rights to use, copy, merge,
publish, distribute, and/or sell copies of the Font Software, and to permit
persons to whom the Font Software is furnished to do so, subject to the
following conditions:

The above copyright and trademark notices and this permission notice shall
be included in all copies of one or more of the Font Software typefaces.

The Font Software may be modified, altered, or added to, and in particular
the designs of glyphs or characters in the Fonts may be modified and
additional glyphs or characters may be added to the Fonts, only if the fonts
are renamed to names not containing either the words "Bitstream" or the word
"Vera".

This License becomes null and void to the extent applicable to Fonts or Font
Software that has been modified and is distributed under the "Bitstream
Vera" names.

The Font Software may be sold as part of a larger software package but no
copy of one or more of the Font Software typefaces may be sold by itself.

THE FONT SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
OR IMPLIED, INCLUDING BUT NOT LIMITED TO ANY WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT OF COPYRIGHT, PATENT,
TRADEMARK, OR OTHER RIGHT. IN NO EVENT SHALL BITSTREAM OR THE GNOME
FOUNDATION BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, INCLUDING
ANY GENERAL, SPECIAL, INDIRECT, INCIDENTAL, OR CONSEQUENTIAL DAMAGES,
WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF
THE USE OR INABILITY TO USE THE FONT SOFTWARE OR FROM OTHER DEALINGS IN THE
FONT SOFTWARE.

Except as contained in this notice, the names of Gnome, the Gnome
Foundation, and Bitstream Inc., shall not be used in advertising or
otherwise to promote the sale, use or other dealings in this Font Software
without prior written authorization from the Gnome Foundation or Bitstream
Inc., respectively. For further information, contact: fonts at gnome dot
org.

## Review status

Technical receipts distinguish actual native renders from resized inspection
sheets, and assembled candidates from reviewed final films. The active model's
tools do not support audio perception: original audio event timing, sample count,
peak level and encoding can be checked programmatically; no claim of subjective
soundtrack listening is made.
