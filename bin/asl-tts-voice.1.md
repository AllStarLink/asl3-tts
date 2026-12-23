% asl-tts-voice(1) ASL3 2026
% Jason McCormick
% December 2026

# NAME

asl-tts-voice - find, install and remove piper voices for asl3-tts

# SYNOPSIS

`asl-tts-voice list [ --remote [ --lang LANG ] [ --quality Q ] [ --refresh ] ]`

`asl-tts-voice install VOICE... [ --name NAME ] [ --force ] [ --no-test ]`

`asl-tts-voice info VOICE [ --speakers ]`

`asl-tts-voice remove VOICE...`

# DESCRIPTION

asl-tts-voice manages the piper voices used by asl-tts(1),
asl-tts-soundpack(1) and asl-tts-nodenames(1). Voices are installed in
/var/lib/piper-tts as a pair of files: VOICE.onnx and VOICE.onnx.json.

**list** shows the male, female and custom choices (see asl-tts(1)) with
what each one uses, then the installed voices; the default is marked
"\*".
With **--remote** it lists the official piper voice catalog instead,
which can be filtered by language (**--lang en** or **--lang en_GB**) and
quality (**--quality low**). The catalog is cached for a day;
**--refresh** downloads it again.

**install** accepts any of:

* a catalog name, such as en\_US-lessac-medium. The download is checked
  against the catalog's MD5 sums.
* a piperhub.org model page, such as
  https://piperhub.org/model/siwis-french-fr-medium/. The page's .onnx
  download link is used, so community voices listed there work too.
* the URL of a .onnx or .onnx.json file, such as a voice on Hugging Face.
  The other file of the pair is fetched from the same place.
* a local .onnx file with its .onnx.json beside it.

**--name** installs the voice under another name, which is useful for
community voices with names like "16Speakers". After installing, a short
test sentence is spoken (silently) to check the voice works with piper;
a voice that fails is removed. Voices marked "Piper+" on piperhub.org
need a different engine and will fail this test.

If python3-onnx is installed, install also adds a phoneme timing output
to the voice. asl3-tts uses it to say short text, such as single words,
clearly: piper voices garble a word said on its own, so it is said at the
end of a sentence and cut out. Without python3-onnx the voice still
works, but single words may come out stretched or garbled; install
python3-onnx and reinstall the voice with **--force** to fix that.

The same step replaces the voice's random noise with fixed noise, so it
says the same text the same way every time. Without it, each run sounds
slightly different.

**info** shows a voice's language, quality, sample rate, default settings
and number of speakers (VOICE may also be male, female or custom); **--speakers** lists every
speaker's id and name
for use with the -s option of the other tools.

**remove** deletes voices installed with **install**. Voices that belong to
a Debian package, such as en\_US-norman-medium and en\_US-kristin-medium,
cannot be removed or replaced with asl-tts-voice; use apt.

# FILES

/etc/asl3-tts/asl3-tts.conf
: voice\_dir, catalog\_url, download\_base and cache\_dir in [voice]

/var/cache/asl3-tts/voices.json
: Cached voice catalog

# EXAMPLE

```
asl-tts-voice list --remote --lang en --quality medium
asl-tts-voice install en_US-ryan-medium
asl-tts-voice install https://piperhub.org/model/16speakers-english-en-medium/ --name en_US-16speakers-medium
asl-tts-voice info en_US-16speakers-medium --speakers
```

# SEE ALSO

asl-tts(1), asl-tts-soundpack(1), asl-tts-nodenames(1)

# COPYRIGHT

Copyright (C) 2026 Jason McCormick and AllStarLink
under the terms of the MIT License.
