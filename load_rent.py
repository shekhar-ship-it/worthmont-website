"""Loads the slimmed Ejari rent contracts (rent_*.csv.gz, made on the Mac by slim_rent.py) into data/tx.duckdb as table rent."""
import duckdb, glob, os, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
src = sys.argv[1] if len(sys.argv) > 1 else '/mnt/user-data/uploads/Public/worthmont-sync'
fs = sorted(glob.glob(os.path.join(src, 'rent_*.csv.gz')))
c = duckdb.connect(os.path.join(ROOT, 'data', 'tx.duckdb'))
c.execute(f"""create or replace table rent as
with raw as (select contract_id id, try_cast(contract_start_date as date) sd, try_cast(annual_amount as double) rent,
  try_cast(nullif(actual_area,'') as double) sqm, area_id::int area_id, try_cast(nullif(project_number,'') as double)::bigint proj,
  nullif(project_name_en,'') proj_name, ejari_property_type_en ptype, ejari_property_sub_type_en psub, contract_reg_type_en reg
  from read_csv({fs!r}, header=true, all_varchar=true))
select distinct on (id) *, sqm * 10.7639 sqft,
  case when ptype in ('Villa', 'Complex Villas') then 'Villa' else 'Apartment' end seg,
  case when psub ilike 'studio%' or ptype = 'Studio' then 'Studio'
       when regexp_matches(psub, '^(\\d)\\s*bed') then regexp_extract(psub, '^(\\d)', 1) || ' B/R'
       when psub ilike '1bed%' then '1 B/R' else null end rooms
from raw where ptype in ('Flat', 'Studio', 'Villa', 'Complex Villas', 'Penthouse') and rent between 5000 and 5000000
  and sd between '2015-01-01' and current_date""")
print(c.execute("select count(*), count(proj), min(sd), max(sd), count(*) filter (where seg='Villa') from rent").fetchone())
print(c.execute("select rooms, count(*) from rent group by 1 order by 2 desc").fetchall())
