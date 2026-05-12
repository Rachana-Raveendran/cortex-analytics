import pandas as pd
import numpy as np
from pathlib import Path

np.random.seed(42)

CARRIERS = ['FedEx', 'UPS', 'DHL', 'XPO', 'J.B. Hunt']
ORIGINS = ['Chicago', 'Los Angeles', 'New York', 'Houston', 'Dallas']
DESTINATIONS = ['Phoenix', 'Seattle', 'Miami', 'Denver', 'Boston']
STATUSES = ['Delivered', 'In Transit', 'Delayed', 'Cancelled', 'Pending']

def generate_freight_data(n=10000):
    np.random.seed(42)
    dates = pd.date_range('2023-01-01', '2024-12-31', periods=n)
    carrier = np.random.choice(CARRIERS, n)
    status = np.random.choice(STATUSES, n, p=[0.55, 0.20, 0.15, 0.05, 0.05])
    delay_days = np.where(status == 'Delayed', np.random.randint(1, 15, n), 0)
    cost = np.round(np.random.uniform(50, 5000, n), 2)
    weight = np.round(np.random.exponential(30, n), 1)

    df = pd.DataFrame({
        'shipment_id':   [f'SHP{str(i).zfill(5)}' for i in range(n)],
        'date':          dates.strftime('%Y-%m-%d'),
        'carrier':       carrier,
        'origin':        np.random.choice(ORIGINS, n),
        'destination':   np.random.choice(DESTINATIONS, n),
        'status':        status,
        'delay_days':    delay_days,
        'cost_usd':      cost,
        'weight_kg':     weight,
        'on_time':       (status != 'Delayed') & (status != 'Cancelled'),
    })
    return df

if __name__ == '__main__':
    df = generate_freight_data(10000)
    out = Path(__file__).parent.parent / 'data' / 'freight.csv'
    out.parent.mkdir(exist_ok=True)
    df.to_csv(out, index=False)
    print(f"Generated {len(df):,} records → {out}")
    print(df.groupby('status').size())
