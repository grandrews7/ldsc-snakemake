import pandas as pd
import os

baseDir = "/data/zusers/andrewsg/LDSC-Snakemake/"
bedDir = baseDir + "BED/"
bedFiles = [bedDir + _ for _ in os.listdir(bedDir)]
print("Running LDSC on...")
print("\n".join(["\t" + _ for _ in bedFiles]))

sumstats_dir = "/zata/zippy/andrewsg/data/ldr/sumstats"
sumstats = os.listdir(sumstats_dir)

rule all:
    input: expand(baseDir + "h2/" + "{sumstats}.txt", sumstats=sumstats)

rule compress:
    input: 
        bedFiles
    output: 
        "BED.tar.gz"
    shell: "tar -czvf {output} {input}"

rule annotate:
    input: 
        "BED.tar.gz"
    output: 
        baseDir + "Annotations.tar.gz"
    threads: 24
    shell:
        """
        tmpDir=/tmp/andrewsg/LDSC
        rm -rf $tmpDir; mkdir -p $tmpDir
        cp {input} $tmpDir
        cd $tmpDir
        tar -xzvf {input}
        touch {output}
        find . -name '*bed' -exec cp {{}} . \;
        singularity exec -B /data/:/data/ -B /zata/:/zata/ --env PYTHONPATH=/ /zata/zippy/andrewsg/bin/ldr.sif python3 -m ldr.annotations --output-directory Annotations --template /zata/zippy/andrewsg/data/ldr/baselineLD_v2.2 --plink-prefix 1000G.EUR.hg38 --template-prefix baselineLD  --plink /zata/zippy/andrewsg/data/ldr/plink_files --snp-list /zata/zippy/andrewsg/data/ldr/w_hm3.snplist --chromosomes 1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22 --file-output-prefix all --j {threads} --files *bed --extend-annotations
        tar -czvf Annotations.tar.gz Annotations
        cp Annotations.tar.gz {output}
        """

rule h2:
    input: "Annotations.tar.gz"
    output: baseDir + "h2/" + "{trait}.txt"
    threads: 24
    resources:
        slurm_partition="4hours",
        runtime=240,
        mem_mb=90000
    shell:
        """
        MINWAIT=10
        MAXWAIT=120
        sleep $((MINWAIT+RANDOM % (MAXWAIT-MINWAIT)))
        tmpDir=/tmp/andrewsg/LDSC/{wildcards.trait}
        rm -rf $tmpDir; mkdir -p $tmpDir
        cp Annotations.tar.gz $tmpDir
        cd $tmpDir
        tar -xzvf Annotations.tar.gz
        singularity exec -B /zata:/zata -B /data:/data --env PYTHONPATH=/ /zata/zippy/andrewsg/bin/ldr.sif python3 -m ldr.h2 --ld-scores Annotations --ld-prefix all --weights /zata/zippy/andrewsg/data/ldr/weights --weights-prefix weights.hm3_noMHC --frequencies /zata/zippy/andrewsg/data/ldr/1000G_Phase3_frq --frequencies-prefix 1000G.EUR.QC --snp-list /zata/zippy/andrewsg/data/ldr/w_hm3.snplist --summary-statistics /zata/zippy/andrewsg/data/ldr/sumstats/{wildcards.trait} --print-coefficients --skip-munge > output.txt
        cp output.txt {output}
        """

            