import unittest
from intent_classifier import classify_intent

class IntentTests(unittest.TestCase):
    def test_requests(self):
        cases = [
            ('Find a wireless mouse for my laptop', False, 'unsupported'),
            ('Explain the meaning of current events', False, 'unsupported'),
            ('What is the best light novel?', False, 'unsupported'),
            ('Find a temperature forecast for Rome', False, 'unsupported'),
            ('Recommend a mechanical keyboard to buy', False, 'unsupported'),
            ('Find a screen protector for my phone', False, 'unsupported'),
            ('Something useful for my desk', False, 'ambiguous'),
            ('Build a wireless mouse using an ESP32', True, 'project'),
            ('Measure the mass of a small object electronically', False, 'project'),
            ('Record acceleration of a toy cart', False, 'project'),
            ('A step counter with audible milestones', False, 'unknown'),
            ('Three SG90 servos', True, 'components'),
            ('Find an Arduino Uno', True, 'components'),
            ('A tabletop tilt indicator with a rotary calibration control', False, 'unknown'),
        ]
        for query, named, expected in cases:
            with self.subTest(query=query):
                self.assertEqual(classify_intent(query, has_named_parts=named), expected)

if __name__ == '__main__': unittest.main()
