"""Create a draft, upload verified assets, then publish using the Actions token."""
import hashlib,json,os,urllib.error,urllib.request
from urllib.parse import quote
from pathlib import Path
from prepare_assets import validate,ROOT
def main():
    release=validate();repo=os.environ['GH_REPO'];token=os.environ['GH_TOKEN']
    def call(url,data=None,method=None,kind='application/json'):
        req=urllib.request.Request(url,data=data,method=method,headers={'Authorization':'Bearer '+token,'Accept':'application/vnd.github+json','Content-Type':kind,'User-Agent':'Design-md-release-publisher','X-GitHub-Api-Version':'2022-11-28'})
        with urllib.request.urlopen(req,timeout=120) as res:return json.load(res)
    endpoint='https://api.github.com/repos/'+repo+'/releases';tag='v'+release['version']
    try:remote=call(endpoint+'/tags/'+tag)
    except urllib.error.HTTPError as exc:
        if exc.code!=404:raise
        remote=call(endpoint,json.dumps({'tag_name':tag,'target_commitish':os.environ['GITHUB_SHA'],'name':'Design.md平台 '+tag,'draft':True,'prerelease':False,'body':'\n\n'.join(release['notes'])+'\n\n仅程序升级，不含案例、截图、离线HTML或运行依赖。安装前仍需预检及确认。'},ensure_ascii=False).encode())
    if not remote['draft']:
        expected={p['asset']:p for p in release['packages']}
        found={a['name']:a for a in remote['assets']}
        for name,p in expected.items():
            assert found[name]['size']==p['bytes'] and found[name].get('digest') in (None,'','sha256:'+p['sha256'])
        assert 'atlas-release.json' in found
        print('Existing release retained: '+remote['html_url']);return
    assets={a['name']:a for a in remote['assets']}
    for name in [p['asset'] for p in release['packages']]+['atlas-release.json']:
        raw=(ROOT/name).read_bytes();digest=hashlib.sha256(raw).hexdigest()
        if name in assets:
            assert assets[name]['size']==len(raw) and assets[name].get('digest')=='sha256:'+digest,'Draft asset mismatch; retained for inspection'
            continue
        uploaded=call('https://uploads.github.com/repos/'+repo+'/releases/'+str(remote['id'])+'/assets?name='+quote(name),raw,kind='application/octet-stream')
        assert uploaded['size']==len(raw) and uploaded.get('digest') in (None,'','sha256:'+digest)
    final=call(endpoint+'/'+str(remote['id']),b'{"draft":false}',method='PATCH')
    print(final['html_url'])
if __name__=='__main__':main()

