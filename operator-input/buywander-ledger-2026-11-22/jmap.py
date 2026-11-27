import json, re, sys, urllib.request
tok = None
for line in open('/home/mazer/claude/command-center/.env.local'):
    if line.startswith('FASTMAIL_API_TOKEN='):
        tok = line.split('=',1)[1].strip().strip('"').strip("'")
H = {'Authorization': 'Bearer '+tok, 'Content-Type': 'application/json'}
def get(url): return json.load(urllib.request.urlopen(urllib.request.Request(url, headers=H)))
def call(api, calls):
    req = urllib.request.Request(api, data=json.dumps({"using":["urn:ietf:params:jmap:core","urn:ietf:params:jmap:mail"],"methodCalls":calls}).encode(), headers=H)
    return json.load(urllib.request.urlopen(req))
s = get('https://api.fastmail.com/jmap/session')
acc = s['primaryAccounts']['urn:ietf:params:jmap:mail']; api = s['apiUrl']
mode = sys.argv[1]
if mode == 'list':
    filt = json.loads(sys.argv[2])
    r = call(api, [["Email/query",{"accountId":acc,"filter":filt,"sort":[{"property":"receivedAt","isAscending":False}],"limit":200},"a"],
                   ["Email/get",{"accountId":acc,"#ids":{"resultOf":"a","name":"Email/query","path":"/ids"},"properties":["id","subject","receivedAt","from","preview"]},"b"]])
    for e in r['methodResponses'][1][1]['list']:
        print(e['id'], e['receivedAt'][:16], (e['from'] or [{}])[0].get('email'), '|', e['subject'], '|', e['preview'][:100].replace('\n',' '))
else:
    r = call(api, [["Email/get",{"accountId":acc,"ids":sys.argv[2:],"properties":["subject","receivedAt","textBody","htmlBody","bodyValues"],"fetchAllBodyValues":True,"maxBodyValueBytes":300000},"b"]])
    for e in r['methodResponses'][0][1]['list']:
        print('#####', e['subject'], e['receivedAt'])
        for part in (e.get('textBody') or e.get('htmlBody') or []):
            v = e['bodyValues'].get(part['partId'],{}).get('value','')
            if part.get('type')=='text/html':
                v = re.sub(r'<style.*?</style>','',v,flags=re.S); v = re.sub(r'<[^>]+>',' ',v); v = re.sub(r'&nbsp;',' ',v); v = re.sub(r'[ \t]+',' ',v); v = re.sub(r'\n\s*\n+','\n',v)
            v = re.sub(r'\( ?http\S+ ?\)', '', v)
            print(v)
