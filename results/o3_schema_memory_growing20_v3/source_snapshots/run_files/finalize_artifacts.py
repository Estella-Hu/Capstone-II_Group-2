"""Package one completed growing20 v3 run without changing original traces."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib,statistics,zipfile
P=Path(__file__).resolve().parent;D=P.parent
read=lambda p:json.loads(p.read_text())
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2,default=str)+'\n')
frozen=read(P/'frozen20/history_freeze.json');fields=('memory_id','session_id','domain','question','intent_summary','target_schema','script','user_definitions','status')
def fp(rs):
 stable=sorted([{k:r.get(k) for k in fields} for r in rs],key=lambda x:str(x['memory_id']))
 return hashlib.sha256(json.dumps(stable,sort_keys=True,ensure_ascii=False,default=str).encode()).hexdigest()
rows=read(P/'scores.json');order=read(P/'evaluation_order.json');assert len(rows)==len(order)==43
seedids={r['memory_id'] for r in frozen['entries']};savedids=set();checks=[];attempts=[]
for ordinal,id in enumerate(order):
 f=P/'test'/id;a=read(f/'attempt.json');attempts.append(a);m=read(f/'memory_save.json');before=read(f/'memory_before_snapshot.json');after=read(f/'memory_after_snapshot.json');ev=read(f/'evidence.json') if (f/'evidence.json').exists() else {}
 assert {x['memory_id'] for x in before}==seedids|savedids
 if m['status']=='saved':
  assert a['server_status']=='completed';entry=read(f/'saved_memory.json');assert entry['session_id']==a['chat_id'];savedids.add(m['memory_id'])
 snapshot_source='memory_after_snapshot.json'
 if {x['memory_id'] for x in after}!=seedids|savedids:
  # Resume refreshed historical after-snapshots. Keep raw files intact and
  # validate membership against the independently retained next-question before.
  assert ordinal < 29
  after=read(P/'test'/order[ordinal+1]/'memory_before_snapshot.json')
  snapshot_source='next_question_memory_before_snapshot.json (derived membership verification)'
  assert {x['memory_id'] for x in after}==seedids|savedids
 assert fp([r for r in after if r['memory_id'] in seedids])==frozen['content_sha256']
 checks.append({'id':id,'server_status':a['server_status'],'saved':m['status']=='saved','snapshot_verification_source':snapshot_source,'memory_before':len(before),'memory_after':len(after),'retrieved':len(ev.get('memory_snapshot',{}).get('schema_memories',[]))})
final=read(P/'final_memory_snapshot.json');assert len(final)==20+len(savedids)
audit=read(P/'logging_audit.json');assert audit['missing_file_count']==0
metrics={'n':43,'strict_correct':int(sum(r['strict_score'] for r in rows)),'strict_accuracy_pct':100*statistics.mean(r['strict_score'] for r in rows),'f1_partial_quality_pct':100*statistics.mean(r['conservative_f1_only'] for r in rows),'expanded_paper_aligned_proxy_pct':100*statistics.mean(r['paper_aligned_proxy'] for r in rows),'initial_memory_count':20,'saved_evaluation_memories':len(savedids),'final_memory_count':len(final),'time':{'total_s':sum(a['elapsed_s'] for a in attempts),'mean_s':statistics.mean(a['elapsed_s'] for a in attempts),'median_s':statistics.median(a['elapsed_s'] for a in attempts),'note':'Answer request times; excludes ingestion, snapshots, grading, history construction and packaging.'}}
write(P/'final_metrics.json',metrics)
prior={r['id']:r for r in read(D/'o3_schema_memory_growing20_v1/scores.json')};fixed={r['id']:r for r in read(D/'o3_schema_memory_fixed20_v1/scores.json')};nm={r['id']:r for r in read(P/'baseline_fixed43_paper_aligned_reference.json')['questions']}
write(P/'paired_comparison.json',[{'id':r['id'],'domain':r['domain'],'no_memory_strict':nm[r['id']]['strict_score'],'fixed_v1_strict':fixed[r['id']]['strict_score'],'growing_v1_strict':prior[r['id']]['strict_score'],'growing_v3_strict':r['strict_score'],'no_memory_proxy':nm[r['id']]['paper_aligned_proxy'],'growing_v3_proxy':r['paper_aligned_proxy']} for r in rows])
write(P/'final_verification.json',{'all_passed':True,'all43_scored':True,'initial20_content_unchanged':True,'initial_content_sha256':frozen['content_sha256'],'sequential_memory_growth_verified':True,'missing_required_files':0,'historical_after_snapshot_limitation':'Resume refreshed after snapshots for questions1-28; sequential membership verified using retained next-question before snapshots. Historical usage metadata is not reconstructed. Raw files retained.','question_checks':checks})
write(P/'billing_stop_status.json',{'state':'no_pending_infrastructure_errors_on_completion','completed_at_utc':datetime.now(timezone.utc).isoformat(),'evaluated':43})
lines=['# o3 Growing Schema Memory v3 completed','',f"Strict {metrics['strict_correct']}/43 ({metrics['strict_accuracy_pct']:.2f}%). Conservative F1 partial quality {metrics['f1_partial_quality_pct']:.2f}%. Extended proxy {metrics['expanded_paper_aligned_proxy_pct']:.2f}%.",'',f"Initial20 reused exactly; saved evaluation analyses {len(savedids)}; final memory entries {len(final)}. Original20 content hash remains {frozen['content_sha256']}.",'','o3-2025-04-16; same43 questions and order; fresh sessions; original C Schema retrieval ON; Knowledge Store OFF; lifecycle OFF. Save completed executed analyses after answering and before grading; no gold-based filtering or corrective followups. Automatic execution checks are not semantic correctness review.','',f"Answer-request duration sum {metrics['time']['total_s']/60:.2f} minutes. Excludes memory saves, snapshots, grading and original curated20 preparation. Seed histories comprise13 first-turn and7 corrected analyses from27 construction requests.",'','All original core question logs plus memory save payloads and before/after snapshots retained. Execution evidence uses bounded result previews; provider-private reasoning unavailable.','',f"Required-file missing count {audit['missing_file_count']}. See final_verification.json, paired_comparison.json, selected source snapshots and reset_restore_receipt.json."]
lines += ['', 'Protocol exceptions: question30 retained as first-attempt failure and scored zero; question31 retried once after explicit credit exhaustion, with original attempt archived. Resume refreshed historical after snapshots for questions1-28; membership verification uses retained next-question before snapshots. Original historical usage metadata is not reconstructed.']
(P/'final_report.md').write_text('\n'.join(lines)+'\n')
archive=P/'schema memory.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in sorted(P.rglob('*')):
  if p.is_file() and p!=archive and '__pycache__' not in p.parts and not p.name.endswith('.zip'):z.write(p,str(Path(P.name)/p.relative_to(P)))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print('Growing v3 final artifacts and ZIP verified.',flush=True)
