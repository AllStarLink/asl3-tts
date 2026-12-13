prefix ?= /usr
pylibdir ?= $(prefix)/lib/asl3-tts/python

PYFILES = $(wildcard asl3tts/*.py)
PY_INSTALLABLES = $(patsubst %, $(DESTDIR)$(pylibdir)/%, $(PYFILES))

.PHONY: install
install:	$(PY_INSTALLABLES)

$(DESTDIR)$(pylibdir)/%: %
	install -D -m 0644 $< $@
