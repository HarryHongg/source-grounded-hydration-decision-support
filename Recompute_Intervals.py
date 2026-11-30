"""Recompute descriptive Wilson intervals from the retained counts."""
import csv, math
from pathlib import Path
p=Path(__file__).resolve().parent/'Descriptive_Wilson_Intervals.csv'
with p.open(newline='') as f:
    records=list(csv.DictReader(f))
for row in records:
    k,n=int(row['numerator']),int(row['denominator'])
    z=1.959963984540054
    d=1+z*z/n
    center=(k/n+z*z/(2*n))/d
    half=z*math.sqrt(k/n*(1-k/n)/n+z*z/(4*n*n))/d
    for key,value in [('wilson_95_lower_percent',100*max(0,center-half)),('wilson_95_upper_percent',100*min(1,center+half))]:
        assert abs(float(row[key])-value)<1e-9, (row,key)
print('Verified',len(records),'descriptive Wilson intervals.')
