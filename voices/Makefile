#
# Packaged piper voices. en_US-kristin-medium (the "female" voice and the
# default) is in the asl3-tts-voice-kristin package; en_US-john-medium (the
# "male" voice) is in the asl3-tts-voice-john package.
#
# Rather than keep 64 MB models in git, 'make fetch' downloads them from a
# fixed revision of the official piper-voices repository and checks them.
# Like the piper wheel, this is done before the source tarball is made so
# the package build needs no network.
#
# 'make install' installs every voice; set VOICES to install only some.
# Each model is installed with an extra output that reports phoneme timing
# and with fixed noise in place of random noise, so it says the same text
# the same way every time (see lib/asl3tts/alignment.py). This needs
# python3-onnx.
#

VOICES = en_US-john-medium en_US-kristin-medium

REVISION = b9110752e0ab85cfcf6fc4606b9a08df4c5c1c25
BASE = https://huggingface.co/rhasspy/piper-voices/resolve/$(REVISION)/en/en_US

URL_en_US-john-medium = $(BASE)/john/medium
SHA256_en_US-john-medium.onnx = 789c6c875726e627ddee93d51d8727859abe9c091c3d141591f4b83c2072e988
SHA256_en_US-john-medium.onnx.json = af60f177b6b550f3d7a302720c0fb89e7f94a82b5dca464775ef63b1c69ba09a

URL_en_US-kristin-medium = $(BASE)/kristin/medium
SHA256_en_US-kristin-medium.onnx = 5849957f929cbf720c258f8458692d6103fff2f0e3d3b19c8259474bb06a18d4
SHA256_en_US-kristin-medium.onnx.json = 5681426d4aead22195de70531eeeeddb46493cfaffc5764b2ea3db73428b651c

ALL_VOICES = en_US-john-medium en_US-kristin-medium
ALL_FILES = $(foreach v, $(ALL_VOICES), $(v).onnx $(v).onnx.json)
FILES = $(foreach v, $(VOICES), $(v).onnx $(v).onnx.json)

prefix ?= /usr
voice_prefix ?= $(prefix)/lib/piper-tts/voices
voice_link_prefix ?= /var/lib/piper-tts

.PHONY: install fetch clean

fetch: $(ALL_FILES)

%.onnx:
	wget -q -O $@.tmp $(URL_$*)/$@
	echo "$(SHA256_$@)  $@.tmp" | sha256sum -c -
	mv $@.tmp $@

%.onnx.json:
	wget -q -O $@.tmp $(URL_$*)/$@
	echo "$(SHA256_$@)  $@.tmp" | sha256sum -c -
	mv $@.tmp $@

install: $(FILES)
	mkdir -p $(DESTDIR)$(voice_prefix) $(DESTDIR)$(voice_link_prefix)
	for f in $(FILES); do \
		case $$f in \
		*.onnx) PYTHONPATH=$(CURDIR)/../lib python3 -m asl3tts.alignment \
				$$f $(DESTDIR)$(voice_prefix)/$$f || exit 1; \
			chmod 0644 $(DESTDIR)$(voice_prefix)/$$f ;; \
		*) install -m 0644 $$f $(DESTDIR)$(voice_prefix)/$$f || exit 1 ;; \
		esac; \
		ln -sf $(voice_prefix)/$$f $(DESTDIR)$(voice_link_prefix)/$$f || exit 1; \
	done

clean:
	rm -f $(ALL_FILES) $(addsuffix .tmp, $(ALL_FILES))
