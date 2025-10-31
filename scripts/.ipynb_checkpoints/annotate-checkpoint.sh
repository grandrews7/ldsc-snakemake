#!/usr/bin/env bash
set -euo pipefail

# Args
while [[ $# -gt 0 ]]; do
  case "$1" in
    --bed-tar) BED_TAR="$2"; shift 2 ;;
    --out-tar) OUT_TAR="$2"; shift 2 ;;
    --sif) SIF="$2"; shift 2 ;;
    --binds) BINDS="$2"; shift 2 ;;
    --template) TEMPLATE="$2"; shift 2 ;;
    --template-prefix) TEMPLATE_PREFIX="$2"; shift 2 ;;
    --plink-dir) PLINK_DIR="$2"; shift 2 ;;
    --plink-prefix) PLINK_PREFIX="$2"; shift 2 ;;
    --snp-list) SNP_LIST="$2"; shift 2 ;;
    --chroms) CHROMS="$2"; shift 2 ;;
    --threads) THREADS="$2"; shift 2 ;;
    *) echo "Unknown arg $1"; exit 1 ;;
  esac
done

CALLER_PWD="$(pwd)"
TMPDIR="$(mktemp -d -p /tmp andrewsg_ldsc_annot_XXXXXX)"
cleanup() { rm -rf "$TMPDIR"; }
trap cleanup EXIT

cp "$BED_TAR" "$TMPDIR"/
cd "$TMPDIR"

tar -xzf "$(basename "$BED_TAR")"

shopt -s nullglob
beds=( beds/*.bed )
if (( ${#beds[@]} == 0 )); then
  echo "No .bed files found under beds/ after extraction" >&2
  exit 2
fi


# Run annotations
singularity exec $BINDS --env PYTHONPATH=/ "$SIF" \
  python3 -m ldr.annotations \
    --output-directory Annotations \
    --template "$TEMPLATE" \
    --template-prefix "$TEMPLATE_PREFIX" \
    --plink-prefix "$PLINK_PREFIX" \
    --plink "$PLINK_DIR" \
    --snp-list "$SNP_LIST" \
    --chromosomes "$CHROMS" \
    --file-output-prefix all \
    --j "$THREADS" \
    --files beds/*.bed \
    --extend-annotations

tar -czf Annotations.tar.gz Annotations
# Resolve OUT_TAR to an absolute path if it is relative
case "$OUT_TAR" in
  /*) OUT_ABS="$OUT_TAR" ;;
  *)  OUT_ABS="$CALLER_PWD/$OUT_TAR" ;;
esac
mkdir -p "$(dirname "$OUT_ABS")"
install -m 0644 Annotations.tar.gz "$OUT_ABS"

