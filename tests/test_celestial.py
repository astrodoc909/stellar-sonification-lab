import unittest
from stellar_lab.celestial import project

class CelestialTests(unittest.TestCase):
    def test_unit_radius(self):
        for ra in range(0,360,15):
            for dec in range(-90,91,15):
                self.assertAlmostEqual(sum(v*v for v in project(ra,dec)),1.)
    def test_front(self):
        self.assertEqual(project(0,0,0,0),(0.,0.,1.))

    def test_earth_disk(self):
        import numpy as np
        from stellar_lab.celestial import earth_disk, GREENWICH_RA
        tex=np.zeros((180,360,3),dtype=np.uint8)
        tex[80:100,170:190,0]=255
        disk=earth_disk(tex,GREENWICH_RA,0,101)
        self.assertAlmostEqual(disk[50,50,0],1.)
        self.assertEqual(disk[0,0,3],0.)
        self.assertEqual(disk[50,50,3],1.)

    def test_depth_split_crossing(self):
        from stellar_lab.celestial import split_depth
        front, rear = split_depth([(0,0,1),(2,4,-1)])
        self.assertEqual(front[:2], [(0,0),(1,2)])
        self.assertEqual(rear, [(1,2),(2,4)])

    def test_depth_split_disjoint_runs(self):
        import math
        from stellar_lab.celestial import split_depth
        front, rear = split_depth([(0,0,1),(1,0,-1),(2,0,1)])
        self.assertTrue(math.isnan(front[2][0]))
        self.assertEqual(rear[:3], [(.5,0),(1,0),(1.5,0)])

    def test_depth_split_all_rear(self):
        from stellar_lab.celestial import split_depth
        self.assertEqual(split_depth([(0,0,-1)]), ([], [(0,0)]))
