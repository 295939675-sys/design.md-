"""Negative publication controls. Never use private files or contact the network."""
import hashlib,json,tempfile,zipfile
from pathlib import Path
from prepare_assets import validate

def main(root=Path(__file__).resolve().parent):
    release=validate(root)
    target=release['version'];base=release['packages'][0]['base_version']
    forbidden=('使用说明/private-report.docx','使用说明/inventory.json','data/atlas.sqlite3','atlas/static/private.db','atlas/private.env','atlas/private.key','atlas/private.log','atlas/private-report.docx','scripts/private.pdf','atlas/private.csv','atlas//example.py','atlas/../payload.py')
    for name in forbidden:
        with tempfile.TemporaryDirectory(prefix='public-gate-test-') as temporary:
            folder=Path(temporary)
            files={'atlas/__init__.py':('__version__ = '+repr(target)+'\n').encode(),name:b'synthetic rejection control'}
            checksums={key:hashlib.sha256(raw).hexdigest() for key,raw in files.items()}
            manifest={'format':'atlas-upgrade-v1','scope':'program','base_version':base,'version':target,'notes':['synthetic control'],'sha256':checksums,'base_sha256':{key:None for key in files}}
            archive=folder/'control.zip'
            with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as stream:
                for key,raw in files.items():stream.writestr(key,raw)
                stream.writestr('manifest.json',json.dumps(manifest))
            index={'format':'atlas-release-v1','version':target,'notes':['synthetic control'],'packages':[{'asset':'control.zip','base_version':base,'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()}]}
            (folder/'atlas-release.json').write_text(json.dumps(index),'utf8')
            try:validate(folder)
            except AssertionError:continue
            raise AssertionError('Public release gate admitted a forbidden synthetic artifact: '+name)
    print('Verified program packages and '+str(len(forbidden))+' publication rejection controls')

if __name__=='__main__':main()
