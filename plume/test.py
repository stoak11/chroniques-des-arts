import tempfile,os,pathlib,json
with tempfile.TemporaryDirectory() as d:
 os.environ['STORE']=d
 import app as a
 a.init(); deck=a.deck();assert len(deck)>=12
 x=dict(deck[0],state='Garder',rev=0,op='a'*32)
 assert a.record(x)==a.record(x)==1
 assert len(a.changes(0))==1
 try:a.record(dict(x,op='b'*32))
 except ValueError:pass
 else:raise AssertionError('collision')
 assert a.changes(0)[0]['state']=='Garder'
 print('ok',len(deck))
