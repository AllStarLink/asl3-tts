% asl-tts(1) ASL3 2026
% Jason McCormick
% December 2026

# NAME

asl-tts - ASL text to speech for Asterisk/app\_rpt

# SYNOPSIS

`asl-tts -n NODE -t "TEXT" [ -v VOICE ] [ -s SPEAKER ] [ -l SPEED ] [ -cp ]`

`asl-tts -f FILE -t "TEXT" [ -F FORMAT ] [ -v VOICE ] [ -s SPEAKER ] [ -l SPEED ]`

# DESCRIPTION

asl-tts uses the piper text to speech engine to turn text into sound
that Asterisk/app\_rpt can play, so a node can say anything without a
recorded sound file for every word. Piper runs on the node itself; no
cloud service is used.

By default, asl-tts makes app\_rpt speak the text at once on NODE. To make
a sound file for later use, such as an ID or a cron job announcement, use
"-f FILE". Do not give an extension; the format's extension (.ul by
default) is added.

Making speech takes a second or two for short text, and longer for long
text, mostly to load the voice.

Files for speaking are written to /tmp/asl-tts-${USER}/ (as asterisk,
/tmp/asl-tts-asterisk; as root, /tmp/asl-tts-root). They are not
deleted unless "-c" is given, because asl-tts cannot know when Asterisk
has played them. Use a systemd timer or cron job to delete old files if
this becomes a problem.

Speaking requires permission to run "asterisk -rx", so run it as the
asterisk user (preferred) or as root. Making files with "-f" does not.

```
sudo -u asterisk asl-tts -n 1999 -t "Good morning"
```

# VOICES

Installing asl3-tts also installs one voice, en\_US-norman-medium, a US
English male voice. asl-tts offers three choices:

* **male**: en\_US-norman-medium, from the asl3-tts-voice-norman package
  (the default)
* **female**: en\_US-kristin-medium, a US English female voice, from the
  asl3-tts-voice-kristin package ("apt install asl3-tts-voice-kristin")
* **custom**: the voice, speaker and speed set in the config file

```
asl-tts -n 1999 -t "Good evening"            # male
apt install asl3-tts-voice-kristin
asl-tts -n 1999 -v female -t "Good evening"
```

At least one of the two voice packages must stay installed. To use only
the female voice, install asl3-tts-voice-kristin and then remove
asl3-tts-voice-norman; female is then the default.

The default choice and the custom voice's settings are in
/etc/asl3-tts/asl3-tts.conf; "asl-tts-voice list" shows them.

Hundreds more voices, in dozens of languages, are in the piper voice
catalog and on https://piperhub.org/. Install them with asl-tts-voice(1)
and use them by name:

```
asl-tts-voice list --remote --lang en
asl-tts-voice install en_US-libritts_r-medium
asl-tts -n 1999 -v en_US-libritts_r-medium -s 100 -t "Good evening"
```

Voices are kept in /var/lib/piper-tts.

Voice quality: everything is converted to 8 kHz for the radio, so "low"
voices (16 kHz) carry all the sound the node can send. "medium" voices
are larger models that some listeners find more natural; they take about
twice as long to speak. "x\_low" voices are the fastest on slow systems.

# OPTIONS

* **-n NODE**: The node to play on (required unless -f is given)
* **-t "TEXT"**: The text to speak
* **-i FILE**: Read the text from FILE, or from standard input if FILE is "-"
* **-v VOICE**: male, female, custom, or an installed voice name such as
  en\_US-norman-medium (default from the config file, or male if it is installed,
  otherwise female). The older
  form en\_US-norman-medium.onnx also works.
* **-s SPEAKER**: Speaker id or name, for voices with more than one speaker
  (see "asl-tts-voice info VOICE --speakers"); overrides the speaker of
  male, female or custom
* **-l SPEED**: Length scale: below 1.0 speaks faster, above 1.0 slower
* **-f FILE**: Write the speech to FILE instead of playing it
* **-F FORMAT**: Format for -f: ul (default), ulaw, gsm, wav, sln16, alaw
* **-c**: Wait until the speech has played, then delete the file.
  Not suited to long text or cron jobs; clean up separately instead.
* **-p**: Use `rpt playback` (this node and all linked nodes) rather
  than `rpt localplay` (this node only)

# FILES

/etc/asl3-tts/asl3-tts.conf
: Default voice, speaker, speed and other settings

/var/lib/piper-tts
: Installed voices

# EXAMPLE

`asl-tts -n 1999 -t "Good morning"` speaks "Good morning" on node 1999.

Longer messages can be built with shell commands. For example, to speak
the system's public IP address:

```bash
IPADDR=$(wget -q -O - checkip.dyndns.com | grep -Po "[\d\.]+")
asl-tts -n 1999 -t "The IP address is ${IPADDR}"
```

To make a voice ID for rpt.conf's idrecording setting:

```bash
asl-tts -f /etc/asterisk/local/node-id -F ulaw -t "This is N, 0, C, A, L, L"
```

# SEE ALSO

asl-tts-voice(1), asl-tts-soundpack(1), asl-tts-nodenames(1)

# BUGS

Report bugs to https://github.com/AllStarLink/asl3-tts/issues

# COPYRIGHT

Copyright (C) 2024-2026 Jason McCormick and AllStarLink
under the terms of the MIT License.
