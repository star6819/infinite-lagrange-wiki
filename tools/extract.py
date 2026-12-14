import json,sys,os,glob
d,out=sys.argv[1],sys.argv[2]
D={};dec=json.JSONDecoder()
key='Object.assign(window.__ETW_DATA,'
for f in sorted(glob.glob(os.path.join(d,'EnhTreeData*.js'))):
    s=open(f,encoding='utf-8').read()
    i=s.index(key)+len(key)
    obj,_=dec.raw_decode(s,i)
    print(f,len(obj));D.update(obj)
json.dump(D,open(out,'w',encoding='utf-8'),ensure_ascii=False)
print('total',len(D))
