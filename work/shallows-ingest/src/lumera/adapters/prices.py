"""Read explicit merged ranges and commercial terms; never infer a missing price."""
import re, zipfile
from decimal import Decimal
from openpyxl import load_workbook
from ..contracts import Emitter, require, day, key, number
DATE=r'(?:\d{4}-\d{2}-\d{2}|\d{1,2}/\d{1,2}/\d{4}|\d{1,2} [A-Za-z]+ \d{4})'
UNITS={'per 1,000':'USD/1000_items','per 1000':'USD/1000_items','per label':'USD/label','per kg':'USD/kg','per item':'USD/item'}
def parse(path,source):
    with zipfile.ZipFile(path) as archive:
        require(len(archive.infolist())<=2000 and sum(x.file_size for x in archive.infolist())<=80*1024*1024,'WORKBOOK_RESOURCE_LIMIT')
    book=load_workbook(path,data_only=False,read_only=False,keep_links=False); out=Emitter(source)
    try:
        require(len(book.worksheets)<=30 and all(sh.max_row*sh.max_column<=200000 for sh in book),'WORKBOOK_DIMENSION_LIMIT')
        # Identify supplier from explicit company heading or signature, independent of sheet order.
        candidates=[]
        for sheet in book:
            for row in sheet.iter_rows():
                for c in row:
                    if isinstance(c.value,str):
                        m=re.search(r'Signed for (.+?):',c.value,re.I)
                        if m: candidates.append(m[1])
        if not candidates:
            for sheet in book:
                for row in sheet.iter_rows():
                    for c in row:
                        if isinstance(c.value,str) and re.search(r'pricing team',c.value,re.I): candidates.append(re.split(r'\s*[·|–-]\s*pricing team',c.value,flags=re.I)[0])
        require(bool(candidates) and len(set(candidates))==1,'MISSING_OR_AMBIGUOUS_SUPPLIER')
        supplier=candidates[0]; prefix='procurement.'+key(re.sub(r'\s+Packaging$','',supplier,flags=re.I))
        descriptions={}
        sheets=[]
        for sh in book:
            headers=[]
            for row in sh.iter_rows():
                values={str(c.value).strip().lower():c.column for c in row if c.value is not None}
                if {'code','description','unit'}<=values.keys():
                    price=[(a,b) for a,b in values.items() if 'price' in a and '$' in a]
                    if len(price)==1: headers.append((row[0].row,values,price[0]))
            require(len(headers)==1,'UNKNOWN_PRICE_SHEET: '+sh.title)
            h,cols,(price_name,pcol)=headers[0]; update='new' in price_name or 'update' in price_name
            sheets.append((update,sh,h,cols,pcol))
        for update,sh,h,cols,pcol in sorted(sheets,key=lambda x:x[0]):
            meta=[c for row in sh.iter_rows() for c in row if isinstance(c.value,str)]; loc=lambda c: f'{sh.title}!{c.coordinate}'
            def find(pattern):
                matches=[(c,re.search(pattern,c.value,re.I)) for c in meta]; matches=[x for x in matches if x[1]]
                require(len(matches)==1,'MISSING_OR_AMBIGUOUS_PRICE_METADATA: '+pattern); return matches[0]
            if not update:
                term,m=find(r'Prices fixed under agreement\s+([\w-]+),\s*valid\s+('+DATE+r')\s+to\s+('+DATE+r')'); start,end=day(m[2]),day(m[3]); require('us dollars' in term.value.lower(),'UNKNOWN_CURRENCY')
                sig,sm=find(r'Signed for (.+?):\s*(.+?)\.\s*Signed for (.+?):\s*(.+?)\.?$'); by=supplier+'; '+sm[3]; st='documented'
                for n,v,c in [('agreement_id',m[1],term),('price_terms','fixed',term),('supplier_signatory',sm[2],sig),('customer_signatory',sm[4],sig)]: out.add(prefix+'.agreement.'+n,v,s=start,e=end,st=st,loc=loc(c),by=by)
                if 'delivered' in term.value.lower(): out.add(prefix+'.agreement.delivery_terms','delivered',s=start,e=end,loc=loc(term),by=by)
                customer,cm=find(r'Customer no\.\s*([\w-]+)'); out.add(prefix+'.agreement.customer_number',cm[1],s=start,e=end,loc=loc(customer),by=by)
            else:
                term,m=find(r'(?:Price update from|Effective from)\s+('+DATE+r')'); start,end=day(m[1]),''; st='unapproved_update'; by=supplier+' pricing team'
                instr,im=find(r'Use these prices.+'); out.add(prefix+'.price_update.instruction',im[0],s=start,e=end,st=st,loc=loc(instr),by=by)
            ids=set()
            for i in range(h+1,sh.max_row+1):
                c=sh.cell(i,cols['code']); desc=sh.cell(i,cols['description']); unit=sh.cell(i,cols['unit']); p=sh.cell(i,pcol)
                if not any(x.value is not None for x in (desc,unit,p)):
                    continue # section heading/footer or blank
                require(all(x.value is not None for x in (c,desc,unit)),'INCOMPLETE_PRICE_ROW: '+loc(c)); sku=key(c.value); require(sku not in ids,'DUPLICATE_PRICE_CODE: '+sku); ids.add(sku)
                u=UNITS.get(str(unit.value).strip().lower()); require(u,'UNSUPPORTED_PRICE_UNIT: '+str(unit.value))
                pplace=p.coordinate
                if p.value is None:
                    ranges=[r for r in sh.merged_cells.ranges if p.coordinate in r and r.min_col==r.max_col==pcol]
                    require(len(ranges)==1,'MISSING_PRICE: '+loc(p)); r=ranges[0]; p=sh.cell(r.min_row,r.min_col); pplace=str(r)+' merged'
                require(p.data_type!='f' and p.value is not None,'FORMULA_OR_MISSING_PRICE: '+loc(p))
                val=number(str(p.value)); require(val>=0,'NEGATIVE_PRICE')
                k=prefix+'.'+sku; basis=f'{sh.title}!{c.coordinate};{unit.coordinate};{pplace};{term.coordinate}'+('' if update else ';'+sig.coordinate)
                if not update or descriptions.get(sku)!=str(desc.value): out.add(k+'.description',desc.value,s=start,e=end,st=st,loc=loc(desc),by=by); descriptions[sku]=str(desc.value)
                out.add(k+'.unit_price',val,u,start,end,st,basis,by)
                if not update:
                    for label,suffix,unitname in [('min. order','minimum_order','kg' if u=='USD/kg' else 'item'),('lead time (days)','lead_time','day')]:
                        require(label in cols,'MISSING_CONTRACT_COLUMN: '+label); cell=sh.cell(i,cols[label]); require(cell.value is not None and cell.data_type!='f','MISSING_CONTRACT_FIELD: '+loc(cell)); v=number(cell.value,'us'); require(v>=0,'NEGATIVE_CONTRACT_FIELD'); out.add(k+'.'+suffix,v,unitname,start,end,st,loc(cell)+'; '+loc(term),by)
            require(ids,'EMPTY_PRICE_SHEET')
    finally: book.close()
    return out.facts
