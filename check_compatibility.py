import pandas as pd
from compatibility import check_compatibility

parts = pd.DataFrame({
    "name": ["BME280", "BMP280"],
    "quantity": [1, 1]
})

warnings = check_compatibility(parts)

for warning in warnings:
    print(warning)