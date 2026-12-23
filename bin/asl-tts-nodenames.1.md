% asl-tts-nodenames(1) ASL3 2026
% Jason McCormick
% December 2026

# NAME

asl-tts-nodenames - make spoken callsign files for app\_rpt node announcements

# SYNOPSIS

`asl-tts-nodenames [ -n NODE[=TEXT] ]... [ -f FILE ]... [ --local ] [ --all ] [ options ]`

# DESCRIPTION

When app\_rpt announces a node, for example "node 2 0 0 0 connected",
it first looks for a sound file named after the node number in its
nodenames directory, and plays that instead of "node" and the digits.
asl-tts-nodenames makes those files with a piper voice, so connections
are announced by callsign: "W B 6 N I L connected".

Callsigns are looked up in the AllStarLink node database
(https://allmondb.allstarlink.org/, cached for a day), or given on the
command line or in a file. Callsigns are spelled out letter by letter, or
with the phonetic alphabet with **--style phonetic**.

Files go to /var/lib/asterisk/sounds/custom/nodenames. Point app\_rpt at
that directory in the node's stanza in /etc/asterisk/rpt.conf and reload:

```
nodenames = /var/lib/asterisk/sounds/custom/nodenames
```

Running the same command again only makes files whose words or voice
settings changed, so it can run from cron to follow callsign changes in
the node database. **--prune** also removes files this tool made for nodes
that were not selected this time.

# CHOOSING NODES

* **-n NODE**: one node, callsign from the node database
* **-n NODE=TEXT**: one node with the given callsign or words, e.g.
  -n 1999=N0CALL or -n 1999="Main Street repeater"
* **-f FILE**: nodes from a file of "node|callsign|description|location"
  or "node callsign" lines
* **--local**: the nodes defined in rpt.conf
* **--all**: every node in the database. That is over 40,000 files and
  several hundred megabytes; it takes about an hour on a PC and several
  hours on a Raspberry Pi.
* **--nodedb URL|FILE**: use another node database
* **--refresh**: download the node database again

Options may be combined; -n and -f entries win over the database.

# WHAT IS SAID

**-T TEMPLATE** sets the words; the default is "{callsign}". Fields:

* **{callsign}**: the callsign, spelled out
* **{callsign\_raw}**: the callsign as written
* **{node}**: the node number, digit by digit
* **{node\_raw}**: the node number as written
* **{description}**, **{location}**: from the node database

For example: -T "node {node}, {callsign}" or -T "{callsign}, {location}".
Text that is not a callsign (such as "Main Street repeater") is said as
written.

# OTHER OPTIONS

* **--style letters|phonetic**: how to spell callsigns
* **-v VOICE**, **-s SPEAKER**, **-l SPEED**: voice, speaker and speed,
  as for asl-tts(1)
* **-F FORMATS**: comma list of formats (default ulaw)
* **-o DIR**: output directory
* **--force**: rebuild every file
* **--prune**: delete files for nodes not selected this time
* **--dry-run**: show what would be said

# FILES

/etc/asl3-tts/asl3-tts.conf
: Defaults in [nodenames]

DIR/.asl3-tts-nodenames.json
: Record of the words in each file

# EXAMPLE

```
asl-tts-nodenames --local -n 2000 -n 27339
asl-tts-nodenames -n 1999=N0CALL --style phonetic -T "{callsign}, {description}"
asl-tts-nodenames -f my-friends.txt --prune
```

# SEE ALSO

asl-tts(1), asl-tts-voice(1), asl-tts-soundpack(1)

# COPYRIGHT

Copyright (C) 2026 Jason McCormick and AllStarLink
under the terms of the MIT License.
