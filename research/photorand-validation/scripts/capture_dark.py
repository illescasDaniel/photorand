#!/usr/bin/env python3
"""Append-only dark acquisition. Never calls deletion, upload, format or movie APIs.

Run with the project-local gphoto2 Python wheel on PYTHONPATH. Camera operations
are intentionally serialized. Failed/ambiguous captures stop rather than retry.
"""
import argparse
import hashlib
import json
import os
import re
import signal
import subprocess
from pathlib import Path
import shutil
import time
from datetime import datetime, timezone

import gphoto2 as gp

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/dark-20261208"
ALLOWED = {"capturetarget", "capturemode", "focusmode", "f-number", "whitebalance", "iso", "shutterspeed", "imagequality", "imagesize", "dro", "prioritymode"}
BASELINE = {"capturetarget": "sdram", "capturemode": "Single Shot", "focusmode": "Manual", "f-number": "f/8", "whitebalance": "Daylight", "imagequality": "RAW", "imagesize": "Large", "dro": "Off"}
STATUS = ["batterylevel", "d215", "d248", "d249", "d251", "d221"]
STOP_REQUESTED = False
MAX_SAVED_PHOTOS = 250
# First saved RAW reports 5839, so the count immediately before it was 5838.
# Stop within 250 reported shutter actuations too, allowing for failed setup
# attempts that did not produce downloads. This is a conservative extra guard.
MAX_REPORTED_SHUTTER_COUNT = 6088


def request_stop(signum, frame):
    global STOP_REQUESTED
    STOP_REQUESTED = True


def now():
    return datetime.now(timezone.utc).isoformat()


def event(kind, **values):
    row = {"utc": now(), "kind": kind, **values}
    with (DATA / "events.jsonl").open("a") as f:
        f.write(json.dumps(row) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return row


def get(camera, key):
    return camera.get_single_config(key).get_value()


def set_checked(camera, key, value):
    if key not in ALLOWED:
        raise ValueError(f"setting not allowlisted: {key}")
    if get(camera, key) == value:
        return
    w = camera.get_single_config(key)
    if w.get_readonly() or value not in list(w.get_choices()):
        raise ValueError(f"unsupported setting: {key}={value}")
    event("setting_request", key=key, old=w.get_value(), value=value)
    w.set_value(value)
    camera.set_single_config(key, w)
    for _ in range(30):
        time.sleep(0.2)
        actual = get(camera, key)
        if actual == value:
            event("setting_verified", key=key, value=actual)
            return
    raise RuntimeError(f"setting readback mismatch {key}: {actual!r} != {value!r}")


def snapshot(camera):
    return {k: get(camera, k) for k in sorted(ALLOWED | set(STATUS))}


def pending_clear(camera):
    # Sony property notifications can lag the completed download. Wait for fresh
    # zero before the next capture, avoiding libgphoto's pending-buffer cleanup.
    for _ in range(30):
        value = float(get(camera, "d215"))
        if value == 0:
            return
        time.sleep(0.2)
    raise RuntimeError(f"camera has pending image ({value}); stop without draining or discarding it")


def drain_notifications(camera):
    # Sony leaves ObjectAdded notifications after its downloaded object is gone.
    # Consume notifications (not files) before another shutter command.
    for _ in range(80):
        typ, data = camera.wait_for_event(50)
        if typ == gp.GP_EVENT_FILE_ADDED:
            image = camera.file_get(data.folder, data.name, gp.GP_FILE_TYPE_NORMAL)
            out = DATA / f"unsolicited_{time.time_ns()}.bin"
            with out.open("xb") as f:
                f.write(image.get_data_and_size())
                f.flush()
                os.fsync(f.fileno())
            event("unsolicited_preserved", file=str(out), camera_name=data.name)
            raise RuntimeError("unsolicited file preserved; inspect before continuing")
        event("camera_notification", type=typ, data=str(data))
        if typ == gp.GP_EVENT_TIMEOUT:
            return
    raise RuntimeError("notification queue did not settle")


def capture(camera, item):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", item["id"]):
        raise ValueError("capture id must be a plain local filename stem")
    out = DATA / "raw" / f"{item['id']}.ARW"
    if out.exists():
        raise FileExistsError(out)
    saved_count = len(list((DATA/'raw').glob('*.ARW'))) + int((DATA/'pilot_001.ARW').exists())
    if saved_count >= MAX_SAVED_PHOTOS:
        raise RuntimeError('user photo ceiling reached; do not capture')
    previous=[]
    if (DATA/'captures.jsonl').exists():
        previous=[json.loads(line) for line in (DATA/'captures.jsonl').read_text().splitlines()]
    if previous:
        last_path=ROOT/previous[-1]['file']
        count=json.loads(subprocess.check_output(['exiftool','-j','-n','-ShutterCount',str(last_path)],text=True))[0].get('ShutterCount')
        if not isinstance(count,int) or count >= MAX_REPORTED_SHUTTER_COUNT:
            raise RuntimeError('reported shutter-actuation ceiling reached or unavailable; do not capture')
    if shutil.disk_usage(DATA).free < 8 * 1024**3:
        raise RuntimeError("less than 8 GiB local free space")
    pending_clear(camera)
    before = snapshot(camera)
    if before['capturemode'] != 'Single Shot' or before['capturetarget'] != 'sdram':
        raise RuntimeError('single-shot PC-only settings changed; do not capture')
    battery = int(str(before["batterylevel"]).rstrip("%"))
    if battery < 20 or str(before["d251"]) != "0":
        raise RuntimeError(f"battery/heat stop: {before}")
    event("capture_start", item=item, settings=before)
    start = time.monotonic()
    path = camera.capture(gp.GP_CAPTURE_IMAGE)
    event("camera_capture_returned", id=item["id"], camera_folder=path.folder, camera_name=path.name)
    image = camera.file_get(path.folder, path.name, gp.GP_FILE_TYPE_NORMAL)
    data = image.get_data_and_size()
    with out.open("xb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    digest = hashlib.sha256(data).hexdigest()
    # Independently read the persisted file before permitting another exposure.
    h = hashlib.sha256()
    with out.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    if h.hexdigest() != digest:
        raise RuntimeError("persisted file hash mismatch")
    if len(data) < 1_000_000 or not path.name.lower().endswith(".arw"):
        raise RuntimeError(f"unexpected capture preserved at {out}: {path.name}, {len(data)} bytes")
    row = event("capture_saved", item=item, settings=before, file=str(out.relative_to(ROOT)), bytes=len(data), sha256=digest, elapsed_seconds=time.monotonic()-start, camera_folder=path.folder, camera_name=path.name)
    with (DATA / "captures.jsonl").open("a") as f:
        f.write(json.dumps(row)+"\n")
        f.flush()
        os.fsync(f.fileno())
    print(f"SAVED {item['id']} {len(data)} bytes {row['elapsed_seconds']:.2f}s battery={battery}%", flush=True)
    pending_clear(camera)
    drain_notifications(camera)
    if item['module'] in ['compressed_dark','nr_on_10s']:
        modes=json.loads(subprocess.check_output(['exiftool','-j','-RAWFileType','-LongExposureNoiseReduction',str(out)],text=True))[0]
        event('capture_mode_metadata',id=item['id'],modes=modes)
        if item['module']=='compressed_dark' and modes.get('RAWFileType')!='Compressed RAW':
            raise RuntimeError('download preserved but EXIF does not confirm Compressed RAW; stop')
        if item['module']=='nr_on_10s' and modes.get('LongExposureNoiseReduction') not in ['On','On (dark subtracted)']:
            raise RuntimeError('download preserved but EXIF does not confirm active Long Exposure NR; stop')


def main():
    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGUSR1, request_stop)
    p = argparse.ArgumentParser()
    p.add_argument("plan", type=Path)
    p.add_argument("--module")
    p.add_argument("--restore", action="store_true")
    args = p.parse_args()
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA / "raw").mkdir(exist_ok=True)
    plan = json.loads(args.plan.read_text())
    camera = gp.Camera()
    camera.init()
    try:
        # This Sony family needs a startup settling interval before capture.
        time.sleep(3.5)
        # Refresh initial properties; first responses may be stale Sony defaults.
        for _ in range(3):
            camera.get_config()
            time.sleep(0.2)
        event("session_open", config=snapshot(camera), library=gp.gp_library_version(0))
        if get(camera, "cameramodel") != "ILCE-7C":
            raise RuntimeError("unexpected camera model; refusing capture")
        pending_clear(camera)
        if args.restore:
            initial = json.loads((DATA / "config-initial.json").read_text())
            by_name = {r["path"].split("/")[-1]:r["value"] for r in initial}
            for key in ALLOWED:
                if key in by_name:
                    set_checked(camera, key, by_name[key])
            event("settings_restored", config=snapshot(camera))
            return
        for key,value in BASELINE.items():
            set_checked(camera, key, value)
        completed = {json.loads(line)["item"]["id"] for line in (DATA / "captures.jsonl").read_text().splitlines()} if (DATA / "captures.jsonl").exists() else set()
        for item in plan["captures"]:
            if args.module and item["module"] != args.module:
                continue
            if item["id"] in completed:
                continue
            if STOP_REQUESTED or (DATA/'pause-requested').exists():
                event('session_paused_after_safe_download', config=snapshot(camera))
                return
            if get(camera, "capturetarget") != "sdram":
                raise RuntimeError("PC-only capture destination changed")
            for key in ["iso", "shutterspeed"]:
                set_checked(camera, key, item[key])
            capture(camera, item)
            time.sleep(plan.get("post_download_interval_seconds", 1.5))
        event("session_complete", config=snapshot(camera))
    except BaseException as e:
        event("session_failed", error=repr(e))
        raise
    finally:
        # Releasing the PTP connection neither deletes nor formats media.
        camera.exit()


if __name__ == "__main__":
    main()
