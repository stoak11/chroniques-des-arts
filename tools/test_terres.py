import unittest,sys,importlib.util
class Terre(unittest.TestCase):
 def test_geographie(self):
  self.assertIsNotNone(importlib.util.find_spec('terres'),'module géographique absent')
  import terres as t
  m=t.ground();self.assertTrue(3000<len(m['cells'])<8000);self.assertTrue(80<=len(m['basins'])<=150)
  self.assertTrue(300<=len(m['deposits'])<=600)
  self.assertTrue(.003<=m['share']<=.01)
  self.assertTrue(all(abs(sum(c['soil'])-100)<=1 for c in m['cells']))
  self.assertEqual(t.harvest(0,1,1,1),0)
  self.assertLess(t.fertile([0,100,0,0],.8,.2),t.fertile([100,0,0,0],.8,.2))
if __name__=='__main__':unittest.main()
