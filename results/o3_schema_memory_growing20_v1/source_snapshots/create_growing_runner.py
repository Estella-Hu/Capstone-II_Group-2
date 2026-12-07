from pathlib import Path
root=Path(__file__).resolve().parents[2]
out=root/'Capstone-II_Group-2/results/o3_schema_memory_growing_20261029T040302Z'
source=(Path(__file__).parent/'evaluation_transport.py').read_text()
source=source.replace("OUT = TEAM / 'results/20261027_o3_schema_memory_fixed43'",f"OUT = Path({str(out)!r})")
source=source.replace("cid = 'o3-schema-eval-' + q['id']","cid = 'o3-grow-20261029T040302Z-' + q['id']")
source=source.replace("'use_schema_memory': True}","'use_schema_memory': q['proposed_role'] == 'test'}")
(out/'growing_transport.py').write_text(source)
