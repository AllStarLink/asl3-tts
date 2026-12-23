#
# Build variables
#
SRCNAME = asl3-tts
PKGNAME = $(SRCNAME)
<<<<<<< HEAD
RELVER = 3.0
DEBVER = 2
=======
RELVER = 3.0-4
DEBVER = 1
>>>>>>> e55b1f3 (3.0-4)
RELPLAT ?= deb$(shell lsb_release -rs 2> /dev/null)
ARCH ?= $(shell uname -m)

ifeq ($(ARCH), x86_64)
BARCH = amd64
endif

ifeq ($(ARCH), aarch64)
BARCH = arm64
endif

# The release workflow builds each architecture separately. Only the amd64
# build makes the architecture-independent packages (the voices), so
# the same _all.deb files are not published twice. asl3-tts needs one of
# them, so publish amd64 before arm64 for each Debian release. Override with BUILDTYPE=-b.
ifeq ($(BARCH), amd64)
BUILDTYPE ?= -b
else
BUILDTYPE ?= -B
endif

BUILDABLES = bin lib share conf piper voices

ifdef ${DESTDIR}
DESTDIR=${DESTDIR}
endif

default:
	@echo This does nothing, use 'make install'

install:
	@echo "ARCH: $(ARCH)"
	@echo "BARCH: $(BARCH)"
	$(foreach dir, $(BUILDABLES), $(MAKE) -C $(dir) install || exit 1;)

# Download the piper-tts wheel and the packaged voices (needs network); done before the source
# tarball is made so the package build itself does not need network
fetch:
	$(MAKE) -C piper fetch
	$(MAKE) -C voices fetch

deb:	debclean fetch debprep
	debchange --distribution stable --package $(PKGNAME) \
		--newversion $(EPOCHVER)$(RELVER)-$(DEBVER).$(RELPLAT) \
		"Autobuild of $(EPOCHVER)$(RELVER)-$(DEBVER) for $(RELPLAT)"
	perl -pi -e 's/\@\@ARCH\@\@/$(BARCH)/g' debian/control
	DEB_BUILD_OPTIONS="nostrip noautodbgsym" \
		dpkg-buildpackage $(BUILDTYPE) --no-sign --target-arch=$(BARCH) --target-type=$(ARCH)-linux-gnu
	git checkout debian/changelog debian/control || /bin/true

debchange:
	debchange --newversion $(RELVER)-$(DEBVER)
	debchange --release

debprep: debclean
	(cd .. && \
		rm -f $(PKGNAME)-$(RELVER) && \
		rm -f $(PKGNAME)-$(RELVER).tar.gz && \
		rm -f $(PKGNAME)_$(RELVER).orig.tar.gz && \
		ln -s $(SRCNAME) $(PKGNAME)-$(RELVER) && \
		tar --exclude=".git" -h -zvcf $(PKGNAME)-$(RELVER).tar.gz $(PKGNAME)-$(RELVER) && \
		ln -s $(PKGNAME)-$(RELVER).tar.gz $(PKGNAME)_$(RELVER).orig.tar.gz )

debclean:
	rm -f ../$(PKGNAME)_$(RELVER)*
	rm -f ../$(PKGNAME)-$(RELVER)*
	rm -rf debian/$(PKGNAME)
	rm -f debian/files
	rm -rf debian/.debhelper/
	rm -f debian/debhelper-build-stamp
	rm -f debian/*.substvars
	rm -rf debian/$(SRCNAME)/ debian/.debhelper/
	rm -f debian/debhelper-build-stamp debian/files debian/$(SRCNAME).substvars
	rm -f debian/*.debhelper



