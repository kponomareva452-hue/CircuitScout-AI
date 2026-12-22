"""Run with python check_rules.py from the project directory."""
import unittest
import pandas as pd
from compatibility import check_compatibility


class TestRules(unittest.TestCase):
    def test_examples(self):
        esp, echo = "ESP32 DevKit", "HC-SR04"
        a, b = "BME280", "BMP280"
        cases = [
            ([("MPU6050", 1)], []),
            ([("MPU6050", 2)], ["0x69"]),
            ([("MPU6050", 3)], ["multiplexer"]),
            ([], []),
            ([(esp, 1)], []),
            ([(echo, 1)], []),
            ([(esp, 1), (echo, 1)], ["Echo"]),
            ([(esp, 1), (echo, 0)], []),
            ([(a, 1)], []),
            ([(a, 1), (b, 1)], ["0x76"]),
            ([(b, 2)], ["0x76"]),
            ([(a, 1), (a, 1)], ["0x76"]),
            ([(a, 2), (b, 1)], ["multiplexer"]),
            ([(a, 1), (b, 1), (esp, 1), (echo, 1)], ["0x76", "Echo"]),
        ]
        for rows, expected in cases:
            with self.subTest(rows=rows):
                parts = pd.DataFrame(rows, columns=["name", "quantity"])
                parts["owned"] = parts["quantity"]
                messages = check_compatibility(parts)
                self.assertEqual(len(messages), len(expected))
                for word in expected:
                    self.assertTrue(any(word in msg for msg in messages))
        print(f"{len(cases)} compatibility cases passed.")


if __name__ == "__main__":
    unittest.main()
