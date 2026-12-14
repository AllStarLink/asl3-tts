prefix ?= /usr
sharedir ?= $(prefix)/share/asl3-tts

FILES = $(shell find manifests -type f)
INSTALLABLES = $(patsubst %, $(DESTDIR)$(sharedir)/%, $(FILES))

.PHONY: install
install:	$(INSTALLABLES)

$(DESTDIR)$(sharedir)/%: %
	install -D -m 0644 "$<" "$@"
