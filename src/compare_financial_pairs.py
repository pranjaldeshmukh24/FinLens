"""Step 38B.3: explicitly authorized pair-only local arithmetic; no general retrieval."""
import argparse
from decimal import Decimal, ROUND_HALF_UP, localcontext
import json
import os
from pathlib import Path
import sys
try:
    from . import prepare_comparison_review as review
except ImportError:
    import prepare_comparison_review as review

prep=review.prep
require=prep.require
VERSION='step38b3_reported_pair_arithmetic_v1'
OUT=prep.OUTPUT/'comparison_authorization_v1'
PACKET='cbbafb415f1abff91da310f27cb3dd9bcefaf760163f87749bbab87bee76ba6b'
ACK='AUTHORIZE FOUR LOCAL PAIRS'
OPERATIONS={'P1':('side_by_side','absolute_difference'),'P2':('side_by_side','absolute_difference'),'P3':('reported_yoy_growth',),'P4':('reported_yoy_growth',)}
LIMITS={'P1':'Cross-sector reported asset totals; not a measure of business quality.',
        'P2':'Cross-sector reported revenue from operations, not gross revenue or total income. Reliance FY25 includes a disclosed media acquisition.',
        'P3':'Reported revenue growth, not organic or constant-scope growth. TCS FY25 discloses an asset acquisition.',
        'P4':'Reported revenue growth, not organic or constant-scope growth. Reliance FY25 discloses a media reverse acquisition.'}


def reviewed(root):
    p=review.load(root)
    digest=prep.canonical_hash(p)
    require(digest==PACKET,'Comparison packet differs from the reviewed snapshot.')
    require(prep.canonical_hash(prep.read_json(root/review.OUT/'packet.json'))==digest,'Saved packet differs.')
    require(p['permissions_granted'] is False and p['production_validated'] is False,'Unexpected packet permissions.')
    require(set(p['records'])==set(review.SPECS) and set(p['pairs'])==set(OPERATIONS),'Unexpected packet scope.')
    ds={}
    for k in OPERATIONS:
        d=prep.read_json(root/review.OUT/f'{k}_decision.json')
        require(d['pair_id']==k and d['packet_sha256']==digest and d['verdict']=='source_and_scope_match_reported' and d['reviewer_type']=='project_owner_self_review' and d['permissions_granted'] is False,'Missing or incompatible owner review: '+k)
        require(isinstance(d['note'],str) and 5<=len(d['note'].strip())<=2000 and bool(d['reviewed_at_utc']),'Review note/time missing: '+k)
        ds[k]=prep.canonical_hash(d)
        pair=p['pairs'][k]; a,b,kind,purpose=review.PAIRS[k]
        require(pair=={'left':a,'right':b,'kind':kind,'purpose':purpose},'Pair changed.')
        for key in (a,b):
            r=p['records'][key]; m=r['metadata']; t,metric,date,duration=review.SPECS[key]
            require((m['ticker'],m['metric'],m['period_end'],m['duration_months'])==(t,metric,date,duration),'Record semantic key changed.')
            require(m['basis']=='consolidated' and m['unit']=='INR crore' and m['reporting_version']=='original_annual_current_column' and m['evidence_type']=='annual','Record basis/unit/version changed.')
            require(all(m.get(f) is False for f in prep.FLAGS),'Unexpected old record permissions.')
            require(Decimal(r['value']).is_finite() and Decimal(r['value'])>=0,'Invalid numeric value.')
    return p,ds


def grant(p,ds):
    return {'version':VERSION,'packet_sha256':prep.canonical_hash(p),'review_hashes':ds,
            'authorized_pairs':{k:{'records':[p['pairs'][k]['left'],p['pairs'][k]['right']], 'operations':list(v),'qualifier':LIMITS[k]} for k,v in OPERATIONS.items()},
            'owner_attestation_required':True,'owner_review_not_independent':True,'local_only':True,
            'general_retrieval_expanded':False,'original_permissions_modified':False,'cloud_allowed':False,'production_validated':False,'candidate_release_authorized':False}


def authorization(root,create=False,confirmation=None):
    p,ds=reviewed(root); expected=grant(p,ds); path=root/OUT/'authorization.json'
    if create:
        require(confirmation==ACK,'Explicit owner authorization required.')
        path.parent.mkdir(parents=True,exist_ok=True)
        if not path.exists():
            with path.open('x',encoding='utf-8') as f:json.dump(expected,f,indent=2,ensure_ascii=False,allow_nan=False)
    require(path.is_file(),'Run authorize first; no calculations allowed.')
    actual=prep.read_json(path)
    require(prep.canonical_hash(actual)==prep.canonical_hash(expected),'Authorization differs from reviewed evidence or permitted operations.')
    return p,actual


def calculate(p,auth,pair_id,operation):
    # CLI boundary verifies reconstructed authorization every time. No arbitrary operands.
    require(pair_id in OPERATIONS and operation in OPERATIONS[pair_id],'Unsupported pair or operation.')
    require(auth['packet_sha256']==prep.canonical_hash(p),'Packet mismatch.')
    require(auth['local_only'] is True and auth['cloud_allowed'] is False and auth['general_retrieval_expanded'] is False,'Invalid authorization flags.')
    approved=auth['authorized_pairs'][pair_id]
    pair=p['pairs'][pair_id]; keys=[pair['left'],pair['right']]
    require(approved['records']==keys and operation in approved['operations'],'Pair operation not authorized.')
    rows=[p['records'][k] for k in keys]; metas=[r['metadata'] for r in rows]
    a,b=metas
    require(a['metric']==b['metric'] and a['basis']==b['basis']=='consolidated' and a['unit']==b['unit']=='INR crore' and a['duration_months']==b['duration_months'],'Incompatible operands.')
    if pair['kind']=='cross_company':
        require(a['ticker']!=b['ticker'] and a['period_end']==b['period_end'],'Company/date mismatch.')
    else:
        require(a['ticker']==b['ticker'] and a['duration_months']==12 and a['period_end']=='2024-03-31' and b['period_end']=='2025-03-31','Growth period mismatch.')
    with localcontext() as ctx:
        ctx.prec=50
        x,y=[Decimal(r['value']) for r in rows]
        require(x.is_finite() and y.is_finite() and x>=0 and y>=0,'Invalid operands.')
        if operation=='absolute_difference': value=format(abs(y-x),'f');unit='INR crore';formula='abs(right - left)'
        elif operation=='reported_yoy_growth':
            require(x>0,'Nonpositive base; growth undefined.')
            value=format(((y-x)/x*100).quantize(Decimal('0.01'),rounding=ROUND_HALF_UP),'f');unit='percent';formula='(current - prior) / prior * 100'
        else: value=None;unit='INR crore';formula=None
    return {'status':'reported_comparison' if pair['kind']=='cross_company' else 'reported_calculation','pair_id':pair_id,'operation':operation,'value':value,'unit':unit,'formula':formula,'operands':[{'record_id':k,'ticker':m['ticker'],'metric':m['metric'],'period_end':m['period_end'],'duration_months':m['duration_months'],'basis':m['basis'],'value':r['value'],'unit':m['unit'],'source':{f:m[f] for f in ('source_path','source_sha256','locator')},'reporting_version':m['reporting_version'],'operations_scope':m['operations_scope']} for k,r,m in zip(keys,rows,metas)],'qualification':LIMITS[pair_id],'authorization_sha256':prep.canonical_hash(auth),'model_calls':0,'production_validated':False}


# Expected references belong only to the diagnostic check, never computation.
REFERENCES=(('P1','side_by_side',None,('146449','1755986')),('P1','absolute_difference','1609537',('146449','1755986')),('P2','side_by_side',None,('255324','980136')),('P2','absolute_difference','724812',('255324','980136')),('P3','reported_yoy_growth','5.99',('240893','255324')),('P4','reported_yoy_growth','7.18',('914472','980136')))

def check(p,auth):
    checks=[]
    for pair,op,value,operands in REFERENCES:
        r=calculate(p,auth,pair,op)
        passed=r['value']==value and tuple(o['value'] for o in r['operands'])==operands and all(o['source']['source_sha256'] and o['source']['locator']['pdf_page']>0 for o in r['operands'])
        checks.append({'pair':pair,'operation':op,'passed':passed})
    for pair,op in [('P1','reported_yoy_growth'),('P3','absolute_difference'),('P5','side_by_side'),('P2','investment_advice')]:
        try:calculate(p,auth,pair,op);passed=False
        except ValueError:passed=True
        checks.append({'pair':pair,'operation':op,'expected':'blocked','passed':passed})
    return {'version':VERSION,'checks':checks,'cases':len(checks),'passed':sum(c['passed'] for c in checks),'authorized_pairs':len(auth['authorized_pairs']),'local_pair_authorization_only':True,'general_retrieval_expanded':False,'independent_holdout':False,'production_validated':False,'raw_content_in_summary':False,'model_calls':0,'authorization_sha256':prep.canonical_hash(auth)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--local-use-confirmed',action='store_true'); sub=parser.add_subparsers(dest='mode',required=True)
    sub.add_parser('authorize');sub.add_parser('check');c=sub.add_parser('calculate');c.add_argument('pair');c.add_argument('operation')
    args=parser.parse_args()
    if not args.local_use_confirmed:parser.error('Confirm local owner use.')
    os.umask(0o077);sys.addaudithook(review.emb.block_network);root=Path.cwd().resolve()
    try:
        if args.mode=='authorize':
            print('Authorize only the four reviewed TCS/Reliance pairs and their listed operations for local as-reported arithmetic. No additional retrieval, cloud, public deployment or advice. Only confirm if you personally checked the required sources and accept this scope.')
            p,a=authorization(root,True,input(f'Type {ACK}: ').strip())
            result={'version':VERSION,'authorized_pairs':list(a['authorized_pairs']),'authorization_sha256':prep.canonical_hash(a),'local_only':True,'general_retrieval_expanded':False,'production_validated':False}
        else:
            p,a=authorization(root);result=check(p,a) if args.mode=='check' else calculate(p,a,args.pair,args.operation)
        print(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
        if args.mode=='check' and result['passed']!=result['cases']:return 1
    except (ValueError,KeyError,TypeError,OSError,EOFError,ArithmeticError) as exc:parser.exit(1,f'STOP: {exc}\n')
    return 0

if __name__=='__main__':sys.exit(main())
