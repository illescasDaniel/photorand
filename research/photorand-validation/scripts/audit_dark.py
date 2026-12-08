#!/usr/bin/env python3
"""Independent file/metadata/coherence audit of completed dark acquisitions."""
import json
import math
import subprocess
from collections import Counter
from fractions import Fraction
from datetime import datetime

from analyze_dark import ROOT,DATA,OUT,CACHE,records,sha256,save


def main():
    recs=records();issues=[];study=[];all_rows=[]
    for r in recs:
        item=r['item'];path=ROOT/r['file'];cached=CACHE/f"{item['id']}.json"
        if not path.exists():issues.append({'id':item['id'],'issue':'missing download'});continue
        if sha256(path)!=r['sha256']:issues.append({'id':item['id'],'issue':'download SHA256 mismatch'})
        if path.stat().st_size!=r['bytes']:issues.append({'id':item['id'],'issue':'size mismatch'})
        if r['settings']['capturetarget']!='sdram':issues.append({'id':item['id'],'issue':'capture destination not PC-only'})
        if not cached.exists():issues.append({'id':item['id'],'issue':'missing prehash analysis'});continue
        row=json.loads(cached.read_text());e=row['exif'];all_rows.append(row)
        if item['module'].startswith('pilot'):continue
        study.append(row)
        expected={'ExifIFD:ISO':int(item['iso']),'ExifIFD:FNumber':8,'Sony:HighISONoiseReduction':0}
        if not item['module'].startswith('nr_on'):
            expected['Sony:LongExposureNoiseReduction']=0
        if item['module']!='compressed_dark' and not item['module'].startswith('nr_on'):
            expected['SubIFD:SonyRawFileType']=0
            expected['SubIFD:BitsPerSample']=14
        if item['module']=='compressed_dark' and e.get('SubIFD:SonyRawFileType')==0:
            issues.append({'id':item['id'],'issue':'compressed group reports uncompressed RAW type'})
        if item['module'].startswith('nr_on') and e.get('Sony:LongExposureNoiseReduction',0)==0:
            issues.append({'id':item['id'],'issue':'NR-on group does not report enabled NR'})
        for key,value in expected.items():
            if e.get(key)!=value:issues.append({'id':item['id'],'tag':key,'expected':value,'actual':e.get(key,'unknown')})
        if not math.isclose(float(e.get('ExifIFD:ExposureTime',0)),float(Fraction(item['shutterspeed'])),rel_tol=1e-5,abs_tol=1e-8):
            issues.append({'id':item['id'],'issue':'EXIF exposure mismatch'})
        if not row['actual_production_pool_and_digest_match']:issues.append({'id':item['id'],'issue':'production mismatch'})
    times=[datetime.fromisoformat(r['utc']).timestamp() for r in recs]
    if any(b<=a for a,b in zip(times,times[1:])):issues.append({'issue':'host acquisition order not strictly monotonic'})
    counts=[r['exif'].get('Sony:ShutterCount') for r in all_rows]
    steps=Counter(b-a for a,b in zip(counts,counts[1:]) if isinstance(a,int) and isinstance(b,int))
    modes={}
    for row in study:
        key='|'.join([row['item']['module'],row['item']['iso'],row['item']['shutterspeed']])
        if key not in modes:modes[key]={k:v for k,v in row['exif'].items() if any(t in k for t in ['RawFileType','RAWFileType','BitsPerSample','NoiseReduction','ReleaseMode','ElectronicFrontCurtain'])}
    # Include the separately saved first pilot and the user's revised budget.
    pilot=DATA/'pilot_001.ARW'
    pilot_record=json.loads((DATA/'pilot_001.json').read_text())
    pilot_count=json.loads(subprocess.check_output(['exiftool','-j','-n','-ShutterCount',str(pilot)],text=True))[0]['ShutterCount']
    if sha256(pilot)!=pilot_record['sha256'] or pilot.stat().st_size!=pilot_record['bytes']:
        issues.append({'issue':'initial pilot hash/size mismatch'})
    actual_files={str(p.relative_to(ROOT)) for p in (DATA/'raw').glob('*.ARW')}
    if actual_files!={r['file'] for r in recs}:
        issues.append({'issue':'manifest does not account for all saved RAWs in raw/'})
    plan=json.loads((OUT/'revised-plan-250.json').read_text())
    saved_total=len(actual_files)+1
    last_count=counts[-1]
    if saved_total>plan['max_saved_total'] or last_count>plan['max_reported_shutter_count']:
        issues.append({'issue':'user acquisition ceiling exceeded'})
    events=[json.loads(line) for line in (DATA/'events.jsonl').read_text().splitlines()]
    restored=[e for e in events if e['kind']=='settings_restored']
    initial={r['path'].split('/')[-1]:r['value'] for r in json.loads((DATA/'config-initial.json').read_text())}
    settings=restored[-1]['config'] if restored else {}
    restore_keys=['capturetarget','capturemode','focusmode','f-number','whitebalance','iso','shutterspeed','imagequality','imagesize','dro','prioritymode']
    if any(settings.get(k)!=initial[k] for k in restore_keys if k in initial):
        issues.append({'issue':'initial allowlisted settings not restored'})
    budget={'saved_photos_total':saved_total,'study_frames':len(study),'pilots_excluded_total':len(recs)-len(study)+1,'saved_photo_ceiling':plan['max_saved_total'],'first_saved_reported_shutter_count':pilot_count,'inferred_count_before_first_saved':plan['reported_shutter_count_before_first_saved'],'last_saved_reported_shutter_count':last_count,'reported_shutter_count_increase':last_count-plan['reported_shutter_count_before_first_saved'],'reported_shutter_count_ceiling':plan['max_reported_shutter_count'],'initial_pilot_hash_matches':True,'allowlisted_initial_settings_restored':not any(settings.get(k)!=initial[k] for k in restore_keys if k in initial),'settings_restored_utc':restored[-1]['utc'] if restored else None,'restored_settings':{k:settings.get(k) for k in restore_keys},'note':'Counter increase includes two failed setup requests without saved RAWs. It is the camera-reported shutter count, not an independently measured mechanical-cycle count. RAW Uncompressed and Long Exposure NR On were restored manually by the user before the final eight exposures and confirmed in their EXIF.'}
    bit_planes={}
    for module in ['temporal_24','compressed_dark','nr_on_10s']:
        selected=[r for r in study if r['item']['module']==module]
        bit_planes[module]={'frames':len(selected),'bits_per_sample_values':sorted({r['exif']['SubIFD:BitsPerSample'] for r in selected}),'bit_one_fraction_ranges':[[min(r['default']['bit_one_fractions'][bit] for r in selected),max(r['default']['bit_one_fractions'][bit] for r in selected)] for bit in range(4)],'constant_zero_bit_planes_in_every_default_pool':[bit for bit in range(4) if all(r['default']['bit_one_fractions'][bit]==0 for r in selected)]}
    result={'download_records':len(recs),'study_frames':len(study),'pilots_excluded':len(recs)-len(study),'unique_download_hashes':len({r['sha256'] for r in recs}),'unique_study_hashes':len({r['sha256'] for r in study}),'unique_study_pools':len({r['production_pool_sha256'] for r in study}),'download_bytes':sum(r['bytes'] for r in recs),'modules':dict(Counter(r['item']['module'] for r in study)),'elapsed_host_seconds':times[-1]-times[0] if times else 0,'all_targets_pc_only':all(r['settings']['capturetarget']=='sdram' for r in recs),'all_source_api_matches':all(r['actual_production_pool_and_digest_match'] for r in study),'assessed_ingestion_cases':sum(r['assessment'] is not None for r in study),'assessed_refusals':[{'id':r['item']['id'],**r['assessment']} for r in study if r['assessment'] and r['assessment'].get('accepted',r['assessment'].get('matches')) is False],'reported_shutter_count_step_histogram':dict(steps),'condition_modes':modes,'issues':issues,'limitations':['Checks downloads and recorded control path, not an independent before/after inventory of all card files. No delete, format, movie or upload commands are used.','Camera EXIF clock was not changed; acquisition order uses host UTC.','Pilot_001.ARW precedes the append-only manifest and is separately recorded and excluded.','Physical-source entropy remains uncalibrated; uniqueness is not unpredictability.']}
    result['acquisition_budget_and_restoration']=budget
    result['mode_bit_planes']=bit_planes
    save(OUT/'audit.json',result)
    code_paths=sorted((ROOT/'scripts').glob('*dark.py'))+[ROOT/'scripts/analyze.py',ROOT/'config/experiment.json',ROOT/'requirements.txt',ROOT/'requirements-camera.txt',ROOT/'tests/test_metrics.py',ROOT/'tests/test_dark_analysis.py',ROOT/'tests/test_camera_preservation.py']
    save(OUT/'research-code-provenance.json',{'sha256':{str(p.relative_to(ROOT)):sha256(p) for p in code_paths},'tests':['tests/test_metrics.py','tests/test_dark_analysis.py','tests/test_camera_preservation.py']})
    print(json.dumps({k:result[k] for k in ['study_frames','unique_study_hashes','unique_study_pools','all_targets_pc_only','all_source_api_matches','issues']},indent=2))
    if issues:raise SystemExit(1)


if __name__=='__main__':main()
