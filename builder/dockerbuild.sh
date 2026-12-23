#!/bin/bash
#
# Build this repository's packages in a Debian container. The .deb files
# go in _debs beside the repository directory. Nothing is published; see
# publish.sh for that.
#
#   builder/dockerbuild.sh [ -a amd64|arm64 ] [ -o DEBIAN_RELEASE ]
#
# Set DOCKER=podman to build with podman.

set -e

ARCH_ASK=$(dpkg --print-architecture)
OPERATING_SYSTEM=trixie
DOCKER=${DOCKER:-docker}

while [[ $# -gt 0 ]]; do
  case $1 in
    -a|--architecture)
      ARCH_ASK="$2"
      shift 2
      ;;
    -o|--operating-system)
      OPERATING_SYSTEM="$2"
      shift 2
      ;;
    *)
      echo "Unknown option $1" >&2
      exit 1
      ;;
  esac
done

# Docker Hub's name for the architecture
case $ARCH_ASK in
  arm64) ARCH=arm64v8 ;;
  armhf) ARCH=arm32v7 ;;
  *) ARCH=$ARCH_ASK ;;
esac

DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PDIR=$(dirname "$DIR")
ALL_PKG_ROOT=$(dirname "$PDIR")
D_TAG=$(basename "$PDIR" | tr '[:upper:]' '[:lower:]')-builder.$OPERATING_SYSTEM.$ARCH_ASK

echo "Building $(basename "$PDIR") for $OPERATING_SYSTEM/$ARCH_ASK in $ALL_PKG_ROOT/_debs"

"$DOCKER" build -f "$DIR/Dockerfile" -t "$D_TAG" \
  --build-arg ARCH="$ARCH" \
  --build-arg OS="$OPERATING_SYSTEM" \
  --build-arg USER_ID="$(id -u)" \
  --build-arg GROUP_ID="$(id -g)" \
  "$DIR"

"$DOCKER" run --rm -v "$ALL_PKG_ROOT:/build" "$D_TAG"

# "all" packages come only from the amd64 build, so that two different
# builds of the same package are never published
if [ "$ARCH_ASK" != amd64 ]; then
  "$DOCKER" run --rm -v "$ALL_PKG_ROOT:/build" --entrypoint /bin/sh "$D_TAG" \
    -c 'rm -f /build/_debs/*_all.deb'
fi

ls -l "$ALL_PKG_ROOT/_debs"
