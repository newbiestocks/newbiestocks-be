"""Read the official BI public RDG table; never guess missing event hours."""
from datetime import date, timedelta
from html.parser import HTMLParser
import re
import time
import httpx

URL='https://www.bi.go.id/id/publikasi/kalender/default.aspx'
MONTHS={name:index for index,name in enumerate(['januari','februari','maret','april','mei','juni','juli','agustus','september','oktober','november','desember'],1)}


class Tables(HTMLParser):
    def __init__(self):
        super().__init__(); self.tables=[]; self.table=None; self.row=None; self.cell=None; self.depth=0
    def handle_starttag(self,tag,attrs):
        if tag=='table':
            self.depth+=1
            if self.depth==1:self.table=[]
        if self.depth==1 and tag=='tr':self.row=[]
        if self.depth==1 and tag in ('td','th'):self.cell=[]
    def handle_data(self,value):
        if self.cell is not None:self.cell.append(value)
    def handle_endtag(self,tag):
        if tag in ('td','th') and self.cell is not None:
            if self.row is not None:self.row.append(' '.join(''.join(self.cell).replace('\u200b','').replace('\ufeff','').split()))
            self.cell=None
        if tag=='tr' and self.row is not None:
            if self.table is not None:self.table.append(self.row)
            self.row=None
        if tag=='table':
            if self.depth==1 and self.table is not None:self.tables.append(self.table); self.table=None
            self.depth=max(0,self.depth-1)


def parse_bi_calendar(html):
    parser=Tables(); parser.feed(html)
    candidates=[]
    for table in parser.tables:
        if not table or [cell.casefold() for cell in table[0]]!=['no','bulan','waktu']:continue
        months={}; events=[]; years=set()
        for cells in table[1:]:
            if len(cells)!=3 or not cells[0].isdigit():continue
            month_name=cells[1].strip('* ').casefold()
            if month_name not in MONTHS:raise ValueError('Bulan RDG tidak dikenali')
            month=MONTHS[month_name]
            match=re.fullmatch(r'[A-Za-z -]+,\s*(\d{1,2})\s*[-?]\s*(\d{1,2})\s+([A-Za-z]+)\s+(20\d{2})',cells[2])
            if not match or match[3].casefold()!=month_name or month in months:raise ValueError('Format jadwal RDG berubah')
            start,end,year=int(match[1]),int(match[2]),int(match[4])
            first,last=date(year,month,start),date(year,month,end)
            if not 0 <= (last-first).days <= 2:raise ValueError('Rentang RDG tidak wajar')
            months[month]=True; years.add(year)
            for index in range((last-first).days+1):
                events.append({'title':f'RDG Bank Indonesia - {month_name.title()} {year} (hari {index+1})',
                    'region':'Indonesia','scheduled_at':None,'scheduled_date':first+timedelta(days=index),
                    'source':'bi.calendar.rdg','source_url':URL})
        if len(months)!=12 or len(years)!=1:raise ValueError('Jadwal tahunan RDG belum lengkap')
        candidates.append(events)
    if len(candidates)!=1:raise ValueError('Tabel resmi RDG tidak ditemukan atau ambigu')
    return candidates[0]


def fetch_bi_calendar(transport=None):
    deadline=time.monotonic()+30
    body=bytearray()
    with httpx.Client(timeout=httpx.Timeout(15,connect=8),follow_redirects=False,transport=transport,
                      headers={'User-Agent':'NewbieStocks/0.1 (official economic calendar reader)'}) as client:
        with client.stream('GET',URL) as response:
            response.raise_for_status()
            for chunk in response.iter_bytes():
                body.extend(chunk)
                if len(body)>4*1024*1024 or time.monotonic()>deadline:raise ValueError('Respons kalender terlalu besar/lambat')
    return parse_bi_calendar(body.decode('utf-8-sig'))
