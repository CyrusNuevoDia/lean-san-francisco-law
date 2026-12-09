#!/usr/bin/env python3
"""Validate current publisher title-page evidence and cross-check Board identifiers."""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
BIC = {'bic:'+s for s in ('building','electrical','existing-building','green-building','housing','mechanical','plumbing')}
KINDS = {'ordinance','resolution','ballot_amendment_approval_date','ballot_measure',
         'administrative_bulletins_approved_through','legislation_adopted_through',
         'map_pointer_no_date_on_title_page','amendment_table_scope'}
ORD = re.compile(r'(\d{1,4})-(\d{2})')


def canonical(value):
    match=ORD.fullmatch(value or '')
    return f'{int(match[1]):04d}-{match[2]}' if match else None


def validate(data,index):
    if data['schemaVersion']!=1 or data['edition']!=index['source']['edition']:
        raise ValueError('edition notice data does not describe the frozen navigation edition')
    groups={g['key']:g for g in index['groups']}
    pages=data['pages']
    scopes={r['scope'] for r in pages}
    if len(scopes)!=len(pages) or scopes != (set(groups)|BIC):
        raise ValueError('duplicate or missing publication scope')
    for r in pages:
        if r['scope'] in BIC:
            if r.get('bookEditionAsPublished')!='2025' or r['collection']!='sf_building':
                raise ValueError('unrecognized BIC title-page context')
        elif r['scope']!=r['collection'] or groups[r['scope']]['url']!=r['sourceUrl']:
            raise ValueError('title page does not match the catalogue root')
        p=urlparse(r['sourceUrl'])
        if (p.scheme!='https' or p.hostname!='codelibrary.amlegal.com' or
                not p.path.startswith(f'/codes/san_francisco/latest/{r["collection"]}/')):
            raise ValueError('wrong source URL for title-page collection')
        if not r['observations']:
            raise ValueError('empty source observations')
        for obs in r['observations']:
            if obs['kind'] not in KINDS:
                raise ValueError('unknown title-page statement kind')
            for key,v in obs.items():
                if key.lower().endswith('dateaspublished'):
                    if date.fromisoformat(v).isoformat()!=v:
                        raise ValueError('noncanonical as-published date')
            if obs['kind']=='ordinance':
                if not canonical(obs['number']) or (obs['file'] and not re.fullmatch(r'\d{6}',obs['file'])):
                    raise ValueError('malformed ordinance observation')
    return pages


def unambiguous_date(text):
    if not isinstance(text,str):
        return None
    for fmt in ('%m/%d/%Y','%m/%d/%y','%Y-%m-%d'):
        try:
            return datetime.strptime(text.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    return None


def board_records(root):
    for year in (2025,2026):
        rows=json.loads((root/'data'/'snapshots'/f'ordinances-{year}.json').read_text())['entries']
        for row in rows:
            yield row['enactment'],row['file'],row.get('effectiveDate'),row['document']
    archive=root/'data'/'archive'/'ordinances.jsonl'
    with archive.open() as stream:
        for raw in stream:
            row=json.loads(raw)
            # Reuse archive display evidence, not PDF filenames, for exact joins.
            ident=row.get('enactment') or row.get('number') or row.get('enactmentAsListed') or row.get('printedNumber')
            file=row.get('fileAsListed')
            if not isinstance(file,str) or not re.fullmatch(r'\d{6}',file.strip()):
                continue
            if canonical(ident) and file:
                links=row.get('documents',[])
                yield ident,file.strip(),unambiguous_date(row.get('effectiveAsListed')),links[0] if len(links)==1 else None


def reconcile(observation,records_by_number):
    ref=canonical(observation['number'])
    pool=records_by_number[ref]
    want=observation.get('file')
    matches=[r for r in pool if not want or r[0]==want]
    if not matches:
        return {'match':'different_file_for_number' if pool else 'not_in_checked_board_rows',
                'boardFilesOnNumber':sorted({r[0] for r in pool})}
    if len(matches)!=1:
        return {'match':'ambiguous_archive_join','boardFilesOnNumber':sorted({r[0] for r in matches})}
    file,effective,document=matches[0]
    notice=observation.get('effectiveDateAsPublished')
    return {'match':'number_and_file_match' if want else 'number_only_no_file_printed',
            'boardFile':file,'boardEffectiveDate':effective,'boardDocument':document,
            'effectiveDateMatch':(effective==notice if effective and notice else None)}


def audit(data,index,records):
    pages=validate(data,index)
    board=defaultdict(list)
    for ident,file,effective,document in records:
        key=canonical(ident)
        if key and (file,effective,document) not in board[key]:
            board[key].append((file,effective,document))
    checks=[]
    for p in pages:
        for item in p['observations']:
            if item['kind']=='ordinance':
                checks.append({'scope':p['scope'],'number':canonical(item['number']),
                               'fileAsPublished':item.get('file'), **reconcile(item,board)})
    return {'titlePages':len(pages),'catalogueCollections':len(index['groups']),
            'bicSubcodes':len(BIC),'observations':sum(len(p['observations']) for p in pages),
            'ordinanceChecks':len(checks),'matchBreakdown':dict(Counter(x['match'] for x in checks)),
            'effectiveDateDiscrepancies':sum(x.get('effectiveDateMatch') is False for x in checks),
            'checks':checks}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--details',action='store_true')
    args=p.parse_args()
    data=json.loads((ROOT/'data'/'edition-notices.json').read_text())
    index=json.loads((ROOT/'data'/'snapshots'/'code-index.json').read_text())
    result=audit(data,index,board_records(ROOT))
    print(json.dumps(result if args.details else {k:v for k,v in result.items() if k!='checks'},
                     indent=2,sort_keys=True))


if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError) as err:
        print(f'editions: {err}',file=sys.stderr)
        raise SystemExit(2)
