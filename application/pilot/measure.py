"""Paired crossover pilot. Supply one matched task pair per anonymous participant."""
from pathlib import Path
import csv,statistics,sys,json,math
HEADER='participant,sequence,task_pair,pdf_seconds,finlens_seconds,pdf_verified,finlens_verified,correct_numbers,numbers_checked,supported_claims,claims_checked'
def evaluate(rows):
    ids=set(); changes=[]; totals=[0]*6; order={'AB':0,'BA':0}
    for r in rows:
        person=r['participant'].strip()
        if not person or person in ids or not r['task_pair'].strip():raise ValueError('One matched task pair per unique anonymous participant')
        ids.add(person)
        order[r['sequence']]+=1
        a,b=[float(r[k]) for k in ['pdf_seconds','finlens_seconds']]
        if not (math.isfinite(a) and math.isfinite(b) and min(a,b)>0):raise ValueError('Use positive times, including time to verify')
        z=[int(r[k]) for k in HEADER.split(',')[5:]]
        pa,pb,n,d,c,m=z
        if min(z)<0 or pa>1 or pb>1 or n>d or c>m:raise ValueError('Check counts and completion flags')
        if pa and pb:changes.append(1-b/a)
        totals=[s+x for s,x in zip(totals,z)]
    a,b,n,d,c,m=totals
    def rate(x,y):return round(x/y,4) if y else None
    return dict(participants=len(ids),order=order,paired_successes=len(changes),
                median_time_reduction=round(statistics.median(changes),4) if changes else None,
                pdf_completion=rate(a,len(ids)),finlens_completion=rate(b,len(ids)),
                numerical_accuracy=rate(n,d),faithfulness=rate(c,m),correct_numbers=n,numbers_checked=d,
                supported_claims=c,claims_checked=m,production_validated=False)
if __name__=='__main__':
    source=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).with_name('pilot.csv')
    with source.open(encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if reader.fieldnames!=HEADER.split(','):raise ValueError('Start from pilot.csv')
        print(json.dumps(evaluate(reader),indent=2))
