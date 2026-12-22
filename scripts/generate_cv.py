#!/usr/bin/env python3
from pathlib import Path
from collections import Counter
import yaml
import re
from datetime import date

DISPLAY_YEARS = 5  # Set to None to display the complete career.
CURRENT_YEAR = date.today().year
FIRST_YEAR = CURRENT_YEAR - DISPLAY_YEARS + 1 if DISPLAY_YEARS is not None else None
from decimal import Decimal, ROUND_HALF_UP
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'generated'
OUT.mkdir(exist_ok=True)

def load(name):
    rows = yaml.safe_load((ROOT / 'data' / (name + '.yaml')).read_text())
    if not isinstance(rows, list):
        raise ValueError(f'{name}: expected a list')
    return rows

def write(name, text):
    (OUT / (name + '.tex')).write_text('% Generated; do not edit.\n' + text + '\n')

def item(year, body):
    return r'\ecvitem{' + str(year) + '}{' + body + '}'

def money(amount, currency):
    return r'\cvmoney{' + str(amount) + '}{' + currency + '}'

def amount(row, key):
    value = row[key]
    if type(value) is not int or value < 0:
        raise ValueError(f'Invalid {key}: {value}')
    return value

# Latest ECB reference rates, fetched once per generator run; never saved.
rates = {'EUR': Decimal(1)}
def eur(value, currency):
    if currency == 'EUR':
        return Decimal(value)
    if len(rates) == 1:
        try:
            xml_data = subprocess.check_output([
                '/usr/bin/curl', '--fail', '--silent', '--show-error',
                '--location', '--max-time', '20',
                'https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml'
            ])
            root = ET.fromstring(xml_data)
            daily = {node.attrib['currency']: Decimal(node.attrib['rate'])
                     for node in root.iter() if 'currency' in node.attrib and 'rate' in node.attrib}
            if not daily or any(not r.is_finite() or r <= 0 for r in daily.values()):
                raise ValueError('Invalid ECB rates')
            rates.update(daily)
        except Exception as exc:
            raise RuntimeError(f'Cannot retrieve latest ECB exchange rates: {exc}') from exc
    if currency not in rates:
        raise ValueError(f'No ECB reference rate for {currency}')
    return Decimal(value) / rates[currency]

def rounded(value):
    return int(value.quantize(Decimal('1'), rounding=ROUND_HALF_UP))

p, g, c, t = (load(n) for n in ('publications','grants','conference_funding','talks'))
outputs = {}
def esc(value):
    mapping = {'&':r'\&','%':r'\%','#':r'\#','_':r'\_','$':r'\$', '{':r'\{','}':r'\}', '\\':r'\textbackslash{}','~':r'\textasciitilde{}','^':r'\textasciicircum{}','β':r'$\beta$','α':r'$\alpha$','γ':r'$\gamma$','★':r'$^\star$'}
    return ''.join(mapping.get(ch,ch) for ch in str(value))

def shorten_authors(authors):
    if len(authors) <= 5 or any('plumed consortium' in a.lower() for a in authors):
        return authors
    own = [i for i, a in enumerate(authors) if a.rstrip('★') == 'M. Bonomi']
    if not own:
        return authors
    keep = set(range(3)) | set(own) | {len(authors)-1}
    for i in own:
        if len(authors)-i-1 <= 3:
            keep.update(range(i+1, len(authors)))
    result = []
    previous = -1
    for i in sorted(keep):
        if i > previous+1:
            result.append('...')
        result.append(authors[i])
        previous = i
    return result

def publication(row):
    authors = ', '.join(r'\textbf{'+esc(a)+'}' if a.rstrip('★') == 'M. Bonomi' else esc(a) for a in shorten_authors(row['authors']))
    if not authors.endswith('.'): authors += '.'
    journal = esc(row['journal'])
    if row.get('volume'): journal += ' '+esc(row['volume'])
    if row['status']=='in_press': journal += ' In press'
    journal += ' ('+str(row.get('publication_year',row['year']))+')'
    if row.get('pages'): journal += ' '+esc(row['pages'])
    if row.get('doi'):
        doi=esc(row['doi']); journal += r' doi: \href{https://doi.org/'+doi+'}{'+doi+'}'
    body=authors+'\n\n'+r'\emph{'+esc(row['title'])+'}.\n\n'+journal+'.'
    if row.get('notes'): body+='\n\n'+esc(row['notes'])
    return body

def talk(row):
    place=row.get('location') or (row.get('city','')+(' ('+row['country']+')' if row.get('country') else ''))
    parts=[r'\emph{'+esc(row['event'])+'}']
    if row.get('institution'): parts.append(esc(row['institution']))
    parts.append(esc(', '.join(v for v in [row.get('date'),place] if v)))
    parts.append(r'\underline{'+esc(row['role'])+'}')
    return '\n\n'.join(parts)

for name, rows, render, category, allowed in [('publications',p,publication,'status',{'published','preprint','in_press'}),('talks',t,talk,'type',{'invited','contributed','poster'})]:
    last = None
    lines = []
    for number, row in enumerate(sorted(rows,key=lambda r:r['year'],reverse=True)):
        if row[category] not in allowed or type(row['year']) is not int:
            raise ValueError(f'Invalid {name} entry: {row}')
        year = row['year']
        if FIRST_YEAR is not None and (year < FIRST_YEAR or (name == 'publications' and year > CURRENT_YEAR)):
            continue
        body = render(row)
        if name == 'publications':
            body = r'\textbf{[' + str(len(rows) - number) + r']}\enspace ' + body
        lines.append(item(year if year != last else '',body))
        last = year
    outputs[name] = '\n\n'.join(lines)
# Selected publications: career-wide, opt-in, most recent first.
selected = sorted((row for row in p if row.get('selected', False) is True),
                  key=lambda row: row['year'], reverse=True)
if len(selected) > 5:
    raise ValueError('Select at most five publications (selected: true)')
outputs['selected_publications'] = '\n\n'.join(
    item('', r'\textbf{[' + str(number) + r']}\enspace ' + publication(row))
    for number, row in enumerate(selected, 1)
)
fund, conf, roles = Counter(), Counter(), Counter()
research_eur = conference_eur = Decimal(0)
lines = []
for row in g:
    lab, total = amount(row,'lab_amount'), amount(row,'total_amount')
    cur, role = row['currency'], row['role']
    if role not in {'PI','co-PI'} or lab > total:
        raise ValueError(f'Invalid research grant: {row}')
    fund[cur] += lab; roles[role] += 1
    research_eur += eur(lab, cur)
    lines.append(item(row['years'],r'\textbf{'+row['agency']+r'}\par '+row['project']+r'\par {\bfseries\num{'+str(lab)+r'}}\slash'+money(total,cur)+', '+role))
outputs['grants']='\n\n'.join(lines)
lines=[]
for row in c:
    val, cur = amount(row,'amount'),row['currency']
    conference_eur += eur(val, cur)
    conf[cur]+=val
    lines.append(item(row['year'],r'\textbf{'+row['agency']+r'}\par '+row['event']+r'\par '+money(val,cur)+', '+row['role']))
outputs['conference_funding']='\n\n'.join(lines)
totals=dict(cvpublications=len(p),cvpreprints=sum(r['status']=='preprint' for r in p),cvgrants=len(g),cvpi=roles['PI'],cvcopi=roles['co-PI'],cvfundingEUR=rounded(research_eur),cvfundingDKK=fund['DKK'],cvconferencegrants=len(c),cvconferenceEUR=rounded(conference_eur),cvconferenceCHF=conf['CHF'],cvtalks=len(t),cvinvitedtalks=sum(r['type']=='invited' for r in t),cvcontributedtalks=sum(r['type']=='contributed' for r in t),cvposters=sum(r['type']=='poster' for r in t),cvscheduled=sum(r['year']>CURRENT_YEAR for r in t))
outputs['summaries']='\n'.join(r'\expandafter\def\csname '+k+r'\endcsname{'+str(v)+'}' for k,v in totals.items())
# Display notes use the same calendar window as the filtered lists.
period = f'{FIRST_YEAR}--{CURRENT_YEAR}' if FIRST_YEAR is not None else ''
pub_note = ('Only publications from the last '+str(DISPLAY_YEARS)+' calendar years ('+period+') are listed below. Full publication list available on '+r'\href{https://scholar.google.com/citations?user=nnVS26YAAAAJ}{Google Scholar}'+'.') if period else ''
talk_note = ('Only presentations from the last '+str(DISPLAY_YEARS)+' calendar years ('+period+') and upcoming talks are listed below.') if period else ''
outputs['summaries'] += '\n'+r'\newcommand{\cvpublicationNote}{'+pub_note+'}'
outputs['summaries'] += '\n'+r'\newcommand{\cvselectedCount}{'+str(len(selected))+'}'
outputs['summaries'] += '\n'+r'\newcommand{\cvtalkNote}{'+talk_note+'}'
# Funding range uses recorded grant start years, not inferred award dates.
start_years = []
for row in g:
    match = re.match(r'^\s*(\d{4})(?!\d)', str(row['years']))
    if not match:
        raise ValueError(f"Invalid grant years: {row['years']}")
    start_years.append(int(match.group(1)))
funding_period = (str(min(start_years)) + '--' + str(max(start_years))
                  if min(start_years) != max(start_years) else str(min(start_years))) if start_years else ''
outputs['summaries'] += '\n'+r'\newcommand{\cvfundingPeriod}{'+funding_period+'}'
# Compact funding display for the first page; exact totals remain in the section.
def compact(value):
    if value >= 1_000_000: return f'{value/1_000_000:.2f}'.rstrip('0').rstrip('.')+'M'
    if value >= 1000: return f'{value/1000:.1f}'.rstrip('0').rstrip('.')+'k'
    return str(value)
outputs['summaries'] += '\n'+r'\newcommand{\cvfundingCompact}{\euro{}'+compact(rounded(research_eur))+'}'
# Supervision: aggregate individual records, never render personal details.
positions = {'Permanent staff': 'Permanent staff', 'Postdoc': 'Postdocs',
             'PhD student': 'PhD students', 'Master student': 'Master students'}
supervision_roles = {'Supervisor': 'Supervision', 'Co-supervisor': 'Supervision',
                     'Mentor': 'Mentoring'}
counts = Counter()
for row in load('supervision'):
    if row.get('position') not in positions or row.get('role') not in supervision_roles:
        raise ValueError('Invalid supervision position or role')
    counts[supervision_roles[row['role']], row['position']] += 1
lines = []
for role in ('Supervision', 'Mentoring'):
    parts = []
    for position, plural in positions.items():
        n = counts[role, position]
        if n:
            parts.append(f'{n} {position if n == 1 else plural}')
    if parts:
        lines.append(item(role, r'\slash '.join(parts)))
outputs['supervision'] = '\n\n'.join(lines)
# Event organization and education: preserve the YAML order and full descriptions.
for name in ('events', 'education'):
    lines = []
    for row in load(name):
        year = str(row['year']).replace('–', '--')
        description = esc(row['description']).replace('“', '``').replace('”', "''").replace('–', '--')
        lines.append(item(esc(year), description))
    outputs[name] = '\n\n'.join(lines)
for name, body in outputs.items(): write(name,body)
print(totals)
