#!/usr/bin/env bash
set -euo pipefail

# ---- Parse args --------------------------------------------------------------
while [[ $# -gt 0 ]]; do
  case "$1" in
    --annot-tar) ANNOT_TAR="$2"; shift 2 ;;
    --out) OUT_TXT="$2"; shift 2 ;;
    --trait) TRAIT_FILE="$2"; shift 2 ;;
    --sif) SIF="$2"; shift 2 ;;
    --binds) BINDS="$2"; shift 2 ;;
    --weights-dir) WEIGHTS_DIR="$2"; shift 2 ;;
    --weights-prefix) WEIGHTS_PREFIX="$2"; shift 2 ;;
    --freq-dir) FREQ_DIR="$2"; shift 2 ;;
    --freq-prefix) FREQ_PREFIX="$2"; shift 2 ;;
    --snp-list) SNP_LIST="$2"; shift 2 ;;
    --sumstats-dir) SUMSTATS_DIR="$2"; shift 2 ;;
    --threads) THREADS="$2"; shift 2 ;;
    *) echo "Unknown arg $1" >&2; exit 1 ;;
  esac
done

# ---- Resolve paths relative to caller CWD ------------------------------------
CALLER_PWD="$(pwd)"

# Make absolute paths for inputs/outputs that might be relative
case "$ANNOT_TAR" in
  /*) ANNOT_ABS="$ANNOT_TAR" ;;
  *)  ANNOT_ABS="$CALLER_PWD/$ANNOT_TAR" ;;
esac

case "$OUT_TXT" in
  /*) OUT_ABS="$OUT_TXT" ;;
  *)  OUT_ABS="$CALLER_PWD/$OUT_TXT" ;;
esac

case "$SUMSTATS_DIR" in
  /*) SUMSTATS_DIR_ABS="$SUMSTATS_DIR" ;;
  *)  SUMSTATS_DIR_ABS="$CALLER_PWD/$SUMSTATS_DIR" ;;
esac

# (We don't strictly need to absolutize these, but it doesn't hurt if you want to.)
# for var in WEIGHTS_DIR FREQ_DIR SNP_LIST; do :; done

# ---- Randomized backoff to de-synchronize launches ---------------------------
# MINWAIT=10; MAXWAIT=120
# sleep $(( MINWAIT + RANDOM % (MAXWAIT - MINWAIT) ))

# ---- Working directory --------------------------------------------------------
TMPDIR="$(mktemp -d -p /tmp andrewsg_ldsc_h2_XXXXXX)"
cleanup() { rm -rf "$TMPDIR"; }
trap cleanup EXIT

# ---- Prepare inputs ----------------------------------------------------------
if [[ ! -f "$ANNOT_ABS" ]]; then
  echo "Missing annotations tarball: $ANNOT_ABS" >&2
  exit 2
fi

if [[ ! -f "$SUMSTATS_DIR_ABS/$TRAIT_FILE" ]]; then
  echo "Missing summary statistics: $SUMSTATS_DIR_ABS/$TRAIT_FILE" >&2
  exit 3
fi

cp -- "$ANNOT_ABS" "$TMPDIR/"
cd "$TMPDIR"
tar -xzf "$(basename "$ANNOT_ABS")"

if [[ ! -d Annotations ]]; then
  echo "Annotations directory not found after extracting $(basename "$ANNOT_ABS")" >&2
  ls -la
  exit 4
fi

# ---- Run h2 inside the container --------------------------------------------
singularity exec $BINDS --env PYTHONPATH=/ "$SIF" \
  python3 -m ldr.h2 \
    --ld-scores Annotations \
    --ld-prefix all \
    --weights "$WEIGHTS_DIR" \
    --weights-prefix "$WEIGHTS_PREFIX" \
    --frequencies "$FREQ_DIR" \
    --frequencies-prefix "$FREQ_PREFIX" \
    --snp-list "$SNP_LIST" \
    --summary-statistics "$SUMSTATS_DIR_ABS/$TRAIT_FILE" \
    --print-coefficients \
    --skip-munge \
  > output.txt

# ---- Install output atomically ----------------------------------------------
mkdir -p "$(dirname "$OUT_ABS")"
install -m 0644 output.txt "$OUT_ABS"
