#
# Install the piper-tts engine (https://github.com/OHF-Voice/piper1-gpl)
# and the onnxruntime inference library from their PyPI wheels into a
# private directory. numpy and pathvalidate come from Debian packages.
#
# onnxruntime is bundled because Debian 13's python3-onnxruntime crashes
# ("Illegal instruction") on the Raspberry Pi 4 and other ARMv8.0 CPUs. The
# PyPI wheel is built for plain ARMv8 and picks faster code at run time on
# newer CPUs. Each wheel is for one Python version (cp311 = Debian 12,
# cp313 = Debian 13), so the one for the build's python3 is used; its
# listed dependencies (flatbuffers, packaging, protobuf) are not needed to
# run models, so they are not installed.
#
# 'make fetch' downloads and checks the wheels for this architecture; it is
# run before the source tarball is made so that the package build itself
# needs no network. Set PIPER_WHEEL or ORT_WHEEL to use a wheel you have.
#

PIPER_VERSION = 1.9.0
ORT_VERSION = 1.32.0
ARCH ?= $(shell uname -m)
PYTAG ?= $(shell python3 -c 'import sys; print("cp%d%d" % sys.version_info[:2])')

WHEEL_x86_64 = piper_tts-$(PIPER_VERSION)-cp39-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64.manylinux_2_28_x86_64.whl
URL_x86_64 = https://files.pythonhosted.org/packages/b0/f4/29ce80959f1eea5092316f9752cb954672b71d984df2c94b8fc26a0be685/$(WHEEL_x86_64)
SHA256_x86_64 = 4be8082097089185fcdc69b7b818413a0294522119d21e90dad511f6b7ab5dc9

WHEEL_aarch64 = piper_tts-$(PIPER_VERSION)-cp39-abi3-manylinux_2_17_aarch64.manylinux2014_aarch64.manylinux_2_28_aarch64.whl
URL_aarch64 = https://files.pythonhosted.org/packages/64/ec/5864493bed0eedda9c362ea0c14f06301f72c8ca51dbf5ac020fe364741b/$(WHEEL_aarch64)
SHA256_aarch64 = 906f77eee7695d42ce15fda6a69559ad281ce834822462d096a4061575015320

ORT_WHEEL_cp311_x86_64 = onnxruntime-$(ORT_VERSION)-cp311-cp311-manylinux_2_28_x86_64.whl
ORT_URL_cp311_x86_64 = https://files.pythonhosted.org/packages/1d/46/e6f356c9539d2eed44126de3421a81e217da2ad91b22dc11b379cb1e384f/$(ORT_WHEEL_cp311_x86_64)
ORT_SHA256_cp311_x86_64 = 5a34fc4dfeb5a7b4a74c95dcba1e773d722abda720b474edf1b0c419dc6d163d

ORT_WHEEL_cp311_aarch64 = onnxruntime-$(ORT_VERSION)-cp311-cp311-manylinux_2_28_aarch64.whl
ORT_URL_cp311_aarch64 = https://files.pythonhosted.org/packages/b7/30/103820b32e9dc1d1fcfc5b519fd2de5bd699d25a25895caf5d726350d1b5/$(ORT_WHEEL_cp311_aarch64)
ORT_SHA256_cp311_aarch64 = 2303372a85299b6757b0e11e1cbf13e410ddf7e10c37f4b37e99d1c90e7daf7c

ORT_WHEEL_cp313_x86_64 = onnxruntime-$(ORT_VERSION)-cp313-cp313-manylinux_2_28_x86_64.whl
ORT_URL_cp313_x86_64 = https://files.pythonhosted.org/packages/92/74/1f7c51522822e93aa91f633ebcd75688e2deebeca5901b2e6da8a8c5ad7c/$(ORT_WHEEL_cp313_x86_64)
ORT_SHA256_cp313_x86_64 = 02ea12a28c069ea8510093d95a7f6ff8126bfd9fc5c0d3381c03b80fb2b424ba

ORT_WHEEL_cp313_aarch64 = onnxruntime-$(ORT_VERSION)-cp313-cp313-manylinux_2_28_aarch64.whl
ORT_URL_cp313_aarch64 = https://files.pythonhosted.org/packages/96/c7/26be6be3ebe42597a521645a7bb18701ce0716af87af0cd2c9281d2e84a5/$(ORT_WHEEL_cp313_aarch64)
ORT_SHA256_cp313_aarch64 = 54d02baff2df38777b4c3cc7af326406fe8b8a48f54720f4c446d2d327920a79

prefix ?= /usr
pylibdir ?= $(prefix)/lib/asl3-tts/python

.PHONY: install fetch clean

ifndef PIPER_WHEEL
ifeq ($(WHEEL_$(ARCH)),)
$(error no piper-tts wheel for architecture $(ARCH); set PIPER_WHEEL=/path/to/wheel)
endif
PIPER_WHEEL = $(WHEEL_$(ARCH))

$(PIPER_WHEEL):
	wget -q -O $@.tmp $(URL_$(ARCH))
	echo "$(SHA256_$(ARCH))  $@.tmp" | sha256sum -c -
	mv $@.tmp $@
endif

ifndef ORT_WHEEL
ifeq ($(ORT_WHEEL_$(PYTAG)_$(ARCH)),)
$(error no onnxruntime wheel for $(PYTAG) on architecture $(ARCH); set ORT_WHEEL=/path/to/wheel)
endif
ORT_WHEEL = $(ORT_WHEEL_$(PYTAG)_$(ARCH))

$(ORT_WHEEL):
	wget -q -O $@.tmp $(ORT_URL_$(PYTAG)_$(ARCH))
	echo "$(ORT_SHA256_$(PYTAG)_$(ARCH))  $@.tmp" | sha256sum -c -
	mv $@.tmp $@
endif

fetch: $(PIPER_WHEEL) $(ORT_WHEEL)

install: $(PIPER_WHEEL) $(ORT_WHEEL)
	mkdir -p $(DESTDIR)$(pylibdir)
	python3 -m pip install --quiet --no-deps --no-index --no-compile \
		--no-warn-script-location --disable-pip-version-check \
		--target $(DESTDIR)$(pylibdir) $(PIPER_WHEEL) $(ORT_WHEEL)
	# console scripts point at the build's python; asl-tts has its own wrappers
	rm -rf $(DESTDIR)$(pylibdir)/bin
	# training code needs torch and is not used here
	rm -rf $(DESTDIR)$(pylibdir)/piper_tts/train
	# onnxruntime's C library (the Python module does not use it) and its
	# model conversion, quantization and training tools
	rm -f $(DESTDIR)$(pylibdir)/onnxruntime/capi/libonnxruntime.so*
	rm -rf $(DESTDIR)$(pylibdir)/onnxruntime/transformers \
		$(DESTDIR)$(pylibdir)/onnxruntime/quantization \
		$(DESTDIR)$(pylibdir)/onnxruntime/tools \
		$(DESTDIR)$(pylibdir)/onnxruntime/datasets
	# wheel build leftovers, and the build path pip records
	rm -f $(DESTDIR)$(pylibdir)/CMakeLists.txt \
		$(DESTDIR)$(pylibdir)/*.dist-info/direct_url.json

clean:
	rm -f *.whl *.whl.tmp
