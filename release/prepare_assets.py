"""Validate owner-supplied public program deltas without executing their code."""
import hashlib,json,re,zipfile,py_compile
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parent
def version(s):
    assert isinstance(s,str) and re.fullmatch(r'\d{1,4}\.\d{1,4}\.\d{1,4}',s)
    return tuple(map(int,s.split('.')))
def validate(root=ROOT):
    release=json.loads((root/'atlas-release.json').read_text(encoding='utf8'))
    assert release['format']=='atlas-release-v1';version(release['version'])
    assert release['notes'] and all(isinstance(n,str) and 0<len(n)<=1000 for n in release['notes'])
    assert 1<=len(release['packages'])<=50
    for asset in release['packages']:
        name=asset['asset'];assert re.fullmatch(r'[A-Za-z0-9_.-]+\.zip',name)
        raw=(root/name).read_bytes();assert len(raw)==asset['bytes']<512*1024**2
        assert hashlib.sha256(raw).hexdigest()==asset['sha256']
        assert version(asset['base_version'])<version(release['version'])
        with zipfile.ZipFile(root/name) as z:
            assert z.testzip() is None
            m=json.loads(z.read('manifest.json'))
            assert m['format']=='atlas-upgrade-v1' and m.get('scope','program')=='program'
            assert m['version']==release['version'] and m['base_version']==asset['base_version']
            assert set(z.namelist())==set(m['sha256'])|{'manifest.json'}
            assert len(z.namelist())==len(set(z.namelist()))
            assert set(m['sha256'])==set(m['base_sha256'])
            assert sum(i.file_size for i in z.infolist())<256*1024**2
            for path,h in m['sha256'].items():
                assert '\\' not in path and ':' not in path and not PurePosixPath(path).is_absolute()
                assert all(p not in ('','..','.') for p in path.split('/'))
                assert path.startswith(('atlas/','scripts/')) or path in ('launch-platform.py','restore-portable.py')
                assert not path.lower().endswith(('.sqlite3','.sqlite','.db','.env','.pem','.pfx','.key','.log','.doc','.pdf','.xlsx','.xls','.csv'))
                assert not path.lower().endswith('.docx') or path=='atlas/templates/homepage-candidate-template.docx'
                assert PurePosixPath(path).as_posix()==path
                content=z.read(path);assert hashlib.sha256(content).hexdigest()==h
                if path.endswith('.py'):compile(content,path,'exec')
            init=z.read('atlas/__init__.py').decode('utf8')
            assert re.search(r'__version__\s*=\s*[\'\"]'+re.escape(m['version'])+r'[\'\"]',init)
    return release
if __name__=='__main__':
    r=validate();print('Validated program-only release v'+r['version'])

