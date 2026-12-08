#!/usr/bin/env python3
"""Prespecified next nonoverlapping chunk after the recorded zero-stream anomaly."""
import hashlib
from photorand import hash_entropy_pool
from photorand.low_level.csprng import generate_chacha20_encryptor
from failures_and_output import output_stats
from analyze import ROOT, CFG, save_json


def main():
    seed=hash_entropy_pool(bytes(4096))  # 4096×4096 synthetic zero sensor, stride64.
    ctx=generate_chacha20_encryptor(seed,False)
    first=ctx.update(bytes(CFG['stream_bytes']))
    assert hashlib.sha256(first).hexdigest()=='468c2431841d2a9e33c1a3620ff9594f3073de2132662826ce99f22dcf5c379f'
    second=ctx.update(bytes(CFG['stream_bytes']))
    save_json(ROOT/'results/output_followup.json',{
        'selection_reason':'Original known-zero first16MiB byte chi-square p=0.0005963052837626515; inspect next fixed16MiB without replacing original.',
        'stream_offset_bytes':CFG['stream_bytes'],'salt':False,'stats':output_stats(second),
        'interpretation':'One exploratory followup, not a battery or cryptographic entropy test. Both chunks fully predictable given the documented input.'})
    print('Recorded next nonoverlapping 16MiB; original result retained')


if __name__=='__main__': main()
