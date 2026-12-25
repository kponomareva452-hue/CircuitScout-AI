import unittest
from requirements import extract_requirements, select_requirements
class Tests(unittest.TestCase):
    def test_extract(self):
        for query, expected in [('Weigh a parcel',{'mass'}),('GPS readout with timestamped card logging',{'position','display','timekeeping'}),('Measure distance with audible feedback',{'distance','sound'}),('Record acceleration of a toy cart',{'acceleration','storage'})]:
            with self.subTest(query=query): self.assertTrue(expected <= extract_requirements(query).keys())
    def test_selection(self):
        cat=['HX711','Arduino Uno','Jumper Wires','LSM6DS3']
        self.assertEqual(set(select_requirements('Weigh a parcel',[],['LSM6DS3'],[],cat)),{'HX711','Arduino Uno','Jumper Wires'})
        self.assertIsNone(select_requirements('Weigh a parcel',['LSM6DS3'],[],[],cat))
        self.assertIsNone(select_requirements('Weigh a parcel',[],[],['HX711'],cat))
if __name__=='__main__': unittest.main()
