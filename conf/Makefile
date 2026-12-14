sysconfdir ?= /etc
localstatedir ?= /var

.PHONY: install
install:	$(DESTDIR)$(sysconfdir)/asl3-tts/asl3-tts.conf
	install -d -m 0755 $(DESTDIR)$(localstatedir)/cache/asl3-tts

$(DESTDIR)$(sysconfdir)/asl3-tts/%: %
	install -D -m 0644 $< $@
