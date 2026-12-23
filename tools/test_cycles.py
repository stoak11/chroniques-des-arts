import unittest,terres as t,importlib.util
class Cycle(unittest.TestCase):
 def test_causality(self):
  self.assertIsNotNone(importlib.util.find_spec('cycles'),'moteur à créer')
  import cycles as c
  m=t.ground();a=c.run(m,'temoin');b=c.run(m,'muet');assert a==c.run(m,'temoin')
  assert a['frames'][0]==b['frames'][0] and a['frames'][-1]!=b['frames'][-1]
  assert 80e6<a['frames'][-1]['pop']<120e6 and not b['cultures']
  assert a['cultures'] and a['depleted'] and a['moves']>0
  assert all(sum(f['net'])==0 for f in a['frames'])
  assert c.run(dict(m,routes=[]),'temoin')['moves']==0
  assert c.exchange([500,0],[100,100],[(0,1,1,0)])[0][1]==100
  assert c.exchange([500,0],[100,100],[])[0][1]==0
if __name__=='__main__':unittest.main()