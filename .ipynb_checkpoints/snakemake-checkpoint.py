import os
from pathlib import Path

configfile: "config.yaml"

# --- Resolve inputs -----------------------------------------------------------

def list_bed_files():
    if "bed_files" in config and config["bed_files"]:
        return sorted(config["bed_files"])
    bed_dir = Path(config["bed_dir"])
    return sorted(str(p) for p in bed_dir.iterdir() if p.is_file() and p.suffix.lower() == ".bed")

def list_traits():
    sdir = Path(config["sumstats_dir"])
    pattern = config.get("sumstats_glob") or "*"
    # trait name is the literal filename we will pass to ldr.h2
    return sorted(p.name for p in sdir.glob(pattern) if p.is_file())

BED_FILES = list_bed_files()
TRAITS = list_traits()[:1]

# --- Paths --------------------------------------------------------------------

WORKDIR         = Path("/zata/zippy/andrewsg/tools/ldsc-snakemake/work")
RESULTS_H2_DIR  = Path("/zata/zippy/andrewsg/tools/ldsc-snakemake/results/h2")
WORKDIR.mkdir(parents=True, exist_ok=True)
RESULTS_H2_DIR.mkdir(parents=True, exist_ok=True)

BED_TARBALL     = WORKDIR / "bed.tar.gz"
ANNOT_TARBALL   = WORKDIR / "annotations.tar.gz"

# --- Convenience strings ------------------------------------------------------

BINDS = " ".join(f"-B {b}" for b in config.get("binds", []))

# --- Default target -----------------------------------------------------------

rule all:
    input:
        expand(RESULTS_H2_DIR / "{trait}.txt", trait=TRAITS)

# rule all:
#     input: ANNOT_TARBALL

# --- Pack all BEDs into a tarball (fast, reproducible input to annotation) ---

rule compress_beds:
    input:
        BED_FILES
    output:
        BED_TARBALL
    log: '/zata/zippy/andrewsg/tools/ldsc-snakemake/logs/compress_beds/compress_beds.log'
    shell:
        r"""
        (
        echo 'Compressing {input}'
        set -euo pipefail
        tar -czf {output} {input} --transform='s|.*/|beds/|'
        ) &> {log}
        """


# --- Run ldr.annotations inside the container --------------------------------

rule annotate:
    input:
        BED_TARBALL
    output:
        ANNOT_TARBALL
    threads:
        config.get("threads_annotate", 24)
    params:
        ldr_sif = config["ldr_sif"],
        binds   = BINDS,
        template = config["annotations_template"],
        template_prefix = config["template_prefix"],
        plink_dir = config["plink_dir"],
        plink_prefix = config["plink_prefix"],
        snp_list = config["snp_list"],
        chroms = config["chromosomes"],
    message:
        "Building LD-score annotations → {output}"
    log: 'logs/annotate/annotate.log'
    shell:
        r"""
        (
        bash scripts/annotate.sh \
          --bed-tar "{input}" \
          --out-tar "{output}" \
          --sif "{params.ldr_sif}" \
          --binds "{params.binds}" \
          --template "{params.template}" \
          --template-prefix "{params.template_prefix}" \
          --plink-dir "{params.plink_dir}" \
          --plink-prefix "{params.plink_prefix}" \
          --snp-list "{params.snp_list}" \
          --chroms "{params.chroms}" \
          --threads {threads}
        ) &> {log}
        """

# --- Per-trait h2 regression --------------------------------------------------

rule h2:
    input:
        ANNOT_TARBALL
    output:
        RESULTS_H2_DIR / "{trait}.txt"
    threads:
        config.get("threads_h2", 24)
    params:
        ldr_sif = config["ldr_sif"],
        binds   = BINDS,
        weights_dir = config["weights_dir"],
        weights_prefix = config["weights_prefix"],
        freq_dir = config["freq_dir"],
        freq_prefix = config["freq_prefix"],
        snp_list = config["snp_list"],
        sumstats_dir = config["sumstats_dir"],
    message:
        "Running LDSC h2 for {wildcards.trait} → {output}"
    log:
        "/zata/zippy/andrewsg/tools/ldsc-snakemake/logs/h2/{trait}.log"
    shell:
        r"""
        (
        bash scripts/run_h2.sh \
          --annot-tar "{input}" \
          --out "{output}" \
          --trait "{wildcards.trait}" \
          --sif "{params.ldr_sif}" \
          --binds "{params.binds}" \
          --weights-dir "{params.weights_dir}" \
          --weights-prefix "{params.weights_prefix}" \
          --freq-dir "{params.freq_dir}" \
          --freq-prefix "{params.freq_prefix}" \
          --snp-list "{params.snp_list}" \
          --sumstats-dir "{params.sumstats_dir}" \
          --threads {threads}
        ) &> {log}
        """
