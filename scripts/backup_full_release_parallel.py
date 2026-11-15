"""Back up exact full campaign roots, verify archive and GitHub SHA, then preserve official raw and prune other untracked raw."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
REPO = 'odixe06/reactive-cyber-deception'
TAG = 'backup-2026-11-15-spe-full'
WORK = ROOT / '.backup-full-20261115'
META = ROOT / 'docs/operation/backup-20261115-full'
NAMES = ['full_ablation_kernel43_3600_20261114', 'full_ablation_resume4_kernel43_3600_20261114', 'full_ablation_resume10_kernel43_3600_20261114']

def run(argv, **kwargs):
    return subprocess.run(argv, check=True, **kwargs)

def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(8*1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

def save(path, value):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, indent=1) + '\n')
    temp.replace(path)

def upload(path):
    digest = sha(path)
    remote = json.loads(subprocess.check_output(['gh','api',f'repos/{REPO}/releases/tags/{TAG}']))
    existing = next((a for a in remote['assets'] if a['name'] == path.name), None)
    if existing and existing.get('digest') == 'sha256:' + digest and existing['size'] == path.stat().st_size:
        print('REMOTE_SHA_REUSED', path.name, flush=True)
        return {'name':path.name,'sha256':digest,'size':existing['size'],'url':existing['browser_download_url']}
    for attempt in range(3):
        try:
            run(['gh','release','upload',TAG,str(path),'--repo',REPO,'--clobber'], timeout=900)
            break
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
            if attempt == 2:
                raise
            remote = json.loads(subprocess.check_output(['gh','api',f'repos/{REPO}/releases/tags/{TAG}']))
            actual = next((a for a in remote['assets'] if a['name'] == path.name), None)
            if actual and actual.get('digest') == 'sha256:' + digest and actual['size'] == path.stat().st_size:
                break
            print('UPLOAD_RETRY', path.name, attempt + 1, flush=True)
    remote = json.loads(subprocess.check_output(['gh','api',f'repos/{REPO}/releases/tags/{TAG}']))
    asset = next(a for a in remote['assets'] if a['name'] == path.name)
    assert asset['digest'] == 'sha256:' + digest, path.name
    assert asset['size'] == path.stat().st_size
    return {'name':path.name,'sha256':digest,'size':asset['size'],'url':asset['browser_download_url']}

WORK.mkdir(exist_ok=True); META.mkdir(exist_ok=True)
repo = json.loads(subprocess.check_output(['gh','repo','view',REPO,'--json','isPrivate']))
assert repo['isPrivate'], 'Private release required'
if subprocess.run(['gh','release','view',TAG,'--repo',REPO],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode:
    run(['gh','release','create',TAG,'--repo',REPO,'--title',TAG,'--notes','Full encrypted campaign raw, partial blocks and frozen sources. Restore index: docs/operation/backup-20261115-full/RESTORE.md'])
receipts=[]
for name in NAMES:
    source=Path('results/official/exp1_spe')/name
    receipt_path=META/(name+'.receipt.json')
    if receipt_path.exists():
        old=json.loads(receipt_path.read_text())
        remote=json.loads(subprocess.check_output(['gh','api',f'repos/{REPO}/releases/tags/{TAG}']))
        by_name={a['name']:a for a in remote['assets']}
        for asset in old['assets']+[old['manifest']]:
            actual=by_name[asset['name']]
            assert actual['digest']=='sha256:'+asset['sha256'] and actual['size']==asset['size']
        receipts.append(old);continue
    # Fail before hashing/compression if interrupted container output is unreadable.
    for parent, dirs, names in os.walk(source, onerror=lambda error: (_ for _ in ()).throw(error)):
        for filename in names:
            with (Path(parent) / filename).open('rb') as stream:
                stream.read(1)
    files=sorted(p for p in source.rglob('*') if p.is_file())
    assert not any(p.is_symlink() for p in source.rglob('*')), 'Symlink requires explicit archive treatment'
    assert not any(p.name=='.env' or p.name.startswith('kaggle.json') for p in files), 'Credential file found'
    hashes={str(p):sha(p) for p in files}
    manifest=META/(name+'.files.json');save(manifest,hashes)
    print('HASHED',name,len(files),flush=True)
    archive=WORK/(name+'.tar.zst')
    if not archive.exists():
        with archive.open('wb') as dst:
            tar=subprocess.Popen(['tar','-cf','-',str(source)],stdout=subprocess.PIPE)
            zstd=subprocess.Popen(['zstd','-3','-T2','-q'],stdin=tar.stdout,stdout=dst)
            tar.stdout.close()
            assert zstd.wait()==0
            assert tar.wait()==0
    # Read archive back and verify every regular member against original file SHA.
    dec=subprocess.Popen(['zstd','-dc',str(archive)],stdout=subprocess.PIPE)
    seen=set()
    with tarfile.open(fileobj=dec.stdout,mode='r|') as tf:
        for member in tf:
            if member.isdir():continue
            assert member.isfile(), member.name
            stream=tf.extractfile(member);h=hashlib.sha256()
            for chunk in iter(lambda:stream.read(8*1024*1024),b''):h.update(chunk)
            assert h.hexdigest()==hashes[member.name],member.name
            seen.add(member.name)
    assert dec.wait()==0
    assert seen==set(hashes)
    print('ARCHIVE_READBACK_PASS',name,flush=True)
    part_size=1900*1024*1024
    part_count=(archive.stat().st_size+part_size-1)//part_size
    # Archive stays immutable while workers independently seek and stage parts.
    # Reserve 8GiB; maximum useful workers = parts bounded by available staging.
    workers=min(part_count, max(1,(shutil.disk_usage(WORK).free-8*1024**3)//part_size))
    assert shutil.disk_usage(WORK).free > part_size+8*1024**3, 'Insufficient staging space'
    print('PARALLEL_UPLOAD',name,'workers',workers,'total_parts',part_count,flush=True)
    def upload_part(index):
        part=WORK/(archive.name+f'.{index:03d}')
        with archive.open('rb') as stream, part.open('wb') as dst:
            stream.seek(index*part_size)
            remaining=part_size
            while remaining:
                chunk=stream.read(min(8*1024*1024,remaining))
                if not chunk:break
                dst.write(chunk);remaining-=len(chunk)
        asset=upload(part)
        part.unlink()
        print('UPLOAD_VERIFIED',name,index,flush=True)
        return asset
    with ThreadPoolExecutor(max_workers=workers) as pool:
        assets=list(pool.map(upload_part,range(part_count)))
    manifest_asset=upload(manifest)
    receipt={'root':str(source),'files':len(files),'archive_sha256':sha(archive),'assets':assets,'manifest':manifest_asset,'verification':'archive member SHA readback + GitHub server asset SHA256/size','local_deleted':False}
    save(receipt_path,receipt);upload(receipt_path)
    archive.unlink();receipts.append(receipt)
# All roots remotely verified before deleting any local raw. Rehash first, then
# delete only exact inventory members which Git does not track.
tracked=set(subprocess.check_output(['git','ls-files','-z']).decode().split('\0'))
for receipt in receipts:
    # Owner requires official evidence to remain available for local inspection.
    if Path(receipt['root']).is_relative_to('results/official'):
        receipt.update(local_deleted=False,local_retained_reason='Owner requires official raw retained locally')
        path=META/(Path(receipt['root']).name+'.receipt.json');save(path,receipt);upload(path)
        print('OFFICIAL_LOCAL_RETAINED',receipt['root'],flush=True)
        continue
    hashes=json.loads((META/(Path(receipt['root']).name+'.files.json')).read_text())
    for name,expected in hashes.items():
        assert sha(Path(name))==expected, 'Local changed: '+name
    deleted=0;freed=0
    for name in hashes:
        if name in tracked:continue
        path=Path(name);freed+=path.stat().st_size;path.unlink();deleted+=1
    source=Path(receipt['root'])
    for p in sorted(source.rglob('*'),key=lambda p:len(p.parts),reverse=True):
        if p.is_dir() and not any(p.iterdir()):p.rmdir()
    receipt.update(local_deleted=True,deleted_files=deleted,deleted_apparent_bytes=freed)
    path=META/(source.name+'.receipt.json');save(path,receipt);upload(path)
    print('LOCAL_PRUNED',source,deleted,freed,flush=True)
save(META/'completion.json',{'status':'BACKUP_VERIFIED_OFFICIAL_LOCAL_RETAINED','release':f'https://github.com/{REPO}/releases/tag/{TAG}','roots':receipts,'disk_free_bytes':shutil.disk_usage(ROOT).free})
upload(META/'completion.json')
print('FULL_BACKUP_OFFICIAL_RETAINED_COMPLETE',flush=True)
