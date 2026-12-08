"""Exercise no-overwrite/no-discard acquisition guards without camera access."""
import sys
from pathlib import Path
import pytest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
pytest.importorskip('gphoto2', reason='Camera-binding tests run separately in the recorded Python3.11 gphoto2 environment')
import capture_dark as c


class Widget:
    def __init__(self,value):self.value=value
    def get_value(self):return self.value


class Camera:
    def __init__(self,pending=0,battery='90%',name='capt_new.ARW',data=None):
        self.pending=pending;self.battery=battery;self.name=name
        self.data=data if data is not None else b'x'*1_100_000
        self.captures=0
    def get_single_config(self,key):
        return Widget({'d215':self.pending,'batterylevel':self.battery,'d251':'0','capturemode':'Single Shot'}.get(key,'sdram'))
    def capture(self,_):
        self.captures+=1
        return type('CapturePath',(),{'folder':'/','name':self.name})()
    def file_get(self,*_):
        data=self.data
        return type('Image',(),{'get_data_and_size':lambda _:data})()
    def wait_for_event(self,_):return c.gp.GP_EVENT_TIMEOUT,None
    def __getattr__(self,key):
        raise AssertionError(f'forbidden/unexpected camera operation: {key}')


@pytest.fixture
def data_root(tmp_path,monkeypatch):
    root=tmp_path/'capture-data';root.mkdir();(root/'raw').mkdir()
    monkeypatch.setattr(c,'DATA',root);monkeypatch.setattr(c,'ROOT',tmp_path)
    monkeypatch.setattr(c.time,'sleep',lambda _:None)
    return root


def item(stem='frame_one'):
    return {'id':stem,'module':'test','iso':'800','shutterspeed':'1/60','block':1,'frame':1}


def test_existing_local_photo_is_never_overwritten(data_root):
    path=data_root/'raw/frame_one.ARW';path.write_bytes(b'preserve this')
    camera=Camera()
    with pytest.raises(FileExistsError):c.capture(camera,item())
    assert camera.captures==0 and path.read_bytes()==b'preserve this'


def test_pending_camera_image_prevents_new_capture(data_root):
    camera=Camera(pending=32769)
    with pytest.raises(RuntimeError,match='pending image'):c.capture(camera,item())
    assert camera.captures==0 and not list((data_root/'raw').iterdir())


def test_low_battery_stops_before_shutter(data_root):
    camera=Camera(battery='19%')
    with pytest.raises(RuntimeError,match='battery/heat'):c.capture(camera,item())
    assert camera.captures==0


def test_download_is_persisted_and_hashed_without_deletion(data_root):
    import json,hashlib
    camera=Camera();c.capture(camera,item())
    assert (data_root/'raw/frame_one.ARW').read_bytes()==camera.data
    row=json.loads((data_root/'captures.jsonl').read_text())
    assert row['sha256']==hashlib.sha256(camera.data).hexdigest()
    assert camera.captures==1


def test_unexpected_download_is_preserved_before_stopping(data_root):
    camera=Camera(name='unexpected.JPG',data=b'JPEG returned unexpectedly')
    with pytest.raises(RuntimeError,match='unexpected capture preserved'):c.capture(camera,item())
    assert (data_root/'raw/frame_one.ARW').read_bytes()==camera.data
    assert camera.captures==1


def test_capture_id_cannot_escape_local_dataset(data_root):
    camera=Camera()
    with pytest.raises(ValueError,match='filename stem'):c.capture(camera,item('../../outside'))
    assert camera.captures==0


def test_user_photo_ceiling_stops_before_shutter(data_root,monkeypatch):
    monkeypatch.setattr(c,'MAX_SAVED_PHOTOS',1)
    (data_root/'raw/earlier.ARW').write_bytes(b'earlier preserved photo')
    camera=Camera()
    with pytest.raises(RuntimeError,match='photo ceiling'):c.capture(camera,item())
    assert camera.captures==0
    assert (data_root/'raw/earlier.ARW').read_bytes()==b'earlier preserved photo'


def test_reported_shutter_ceiling_stops_before_another_exposure(data_root,monkeypatch):
    import json
    path=data_root/'raw/earlier.ARW';path.write_bytes(b'earlier preserved photo')
    (data_root/'captures.jsonl').write_text(json.dumps({'file':'capture-data/raw/earlier.ARW'})+'\n')
    monkeypatch.setattr(c.subprocess,'check_output',lambda *args,**kwargs:json.dumps([{'ShutterCount':6088}]))
    camera=Camera()
    with pytest.raises(RuntimeError,match='shutter-actuation ceiling'):c.capture(camera,item())
    assert camera.captures==0 and path.read_bytes()==b'earlier preserved photo'


def test_continuous_drive_mode_is_refused(data_root):
    camera=Camera();original=camera.get_single_config
    camera.get_single_config=lambda key:Widget('Continuous Shooting Mid') if key=='capturemode' else original(key)
    with pytest.raises(RuntimeError,match='single-shot PC-only'):c.capture(camera,item())
    assert camera.captures==0
