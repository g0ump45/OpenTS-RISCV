"""Convert the pinned Android downloader metadata; never read game data."""
from pathlib import Path
import re,json
r=Path(__file__).resolve().parents[1];j=r.parent.parent/'OpenTS-A/android/app/src/main/java/com/opents/game'
pattern=re.compile(r'new FreewarePackage\(\s*"([^"]+)",\s*"([^"]+)",\s*"([^"]+)",\s*(\d+)L?,\s*"([a-f0-9]+)",\s*(\d+)L?,\s*(\d+)L?,\s*(\d+),\s*(\d+),\s*new FreewarePackage.Entry\[\]\s*\{(.*?)\}\)',re.S)
def packs(name):
    result=[]
    for m in pattern.finditer((j/name).read_text()):
        f=m.groups();entries=[dict(name=n,offset=int(o),bytes=int(b),crc=int(c)) for n,o,b,c in re.findall(r'new FreewarePackage.Entry\("([^"]+)",\s*(\d+)L?,\s*(\d+)L?,\s*(\d+)L?\)',f[9])]
        result.append(dict(name=f[0],label=f[1],url=f[2],bytes=int(f[3]),sha256=f[4],offset=int(f[5]),packed=int(f[6]),properties=int(f[7]),dictionary=int(f[8]),entries=entries))
    return result
en=packs('FreewareManifest.java');local=packs('LocalizedZipManifest.java');assert len(en)==6 and len(local)==2
s=(j/'SpanishManifest.java').read_text();es=dict(page=re.search(r'PAGE = "([^"]+)"',s)[1],bytes=int(re.search(r'BYTES = (\d+)L',s)[1]),sha256=re.search(r'SHA256 = "([a-f0-9]+)"',s)[1],entries=[dict(path=p,name=n,bytes=int(b)) for p,n,b in re.findall(r'new Entry\("([^"]+)", "([^"]+)", (\d+)L\)',s)])
assert len(es['entries'])>50
(r/'packaging/setup-manifests.json').write_text(json.dumps(dict(source_android='f8ca22e',en=en,de=local[0],fr=local[1],es=es),indent=2)+'\n',encoding='utf-8')
print('Exported six base/movie packages, two localized ZIPs and Spanish translation metadata')
