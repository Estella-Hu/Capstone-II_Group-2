"""Finalize logs and comparable files after exactly 43 valid selected v3 attempts."""
from pathlib import Path
import json,hashlib,statistics,zipfile
from datetime import datetime,timezone
P=Path(__file__).resolve().parent;R=P.parents[2];RESULTS=P.parent
read=lambda p:json.loads(p.read_text())
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
rows=read(P/'scores.json');selected=read(P/'selected_attempts.json');order=read(P/'evaluation_order.json');assert len(rows)==len(order)==43
checks=[];attempts=[];required=['request.json','stream.jsonl','attempt.json','state.json','e2e_script.txt','evidence.json','backend.redacted.log','score.json','memory_before_snapshot.json','memory_after_snapshot.json','memory_write_policy.json','memory_ops.json']
frozen=read(P/'frozen20/history_freeze.json');fields=('memory_id','session_id','domain','question','intent_summary','target_schema','script','user_definitions','status')
def fp(rows):
 stable=sorted([{k:r.get(k) for k in fields} for r in rows],key=lambda x:str(x['memory_id']))
 return hashlib.sha256(json.dumps(stable,sort_keys=True,ensure_ascii=False,default=str).encode()).hexdigest()
for id in order:
 f=P/'evaluation'/id/('attempt_'+str(selected[id]));a=read(f/'attempt.json');assert a['server_status']=='completed';attempts.append(a)
 missing=[n for n in required if not (f/n).exists()];assert not missing,(id,missing)
 ev=read(f/'evidence.json');request=read(f/'request.json');snap=ev['memory_snapshot'];settings=ev['request_settings']
 assert settings['model']=='o3-2025-04-16' and settings['schema_effective'] and not settings['knowledge_effective']
 assert request['use_schema_memory'] is True and request['use_memory'] is False and request['plan_mode'] is False
 assert fp(read(f/'memory_before_snapshot.json'))==fp(read(f/'memory_after_snapshot.json'))==frozen['content_sha256']
 checks.append({'id':id,'selected_attempt':selected[id],'retrieved':len(snap['schema_memories']),'schema_context_present':bool(snap['schema_context']),'missing':missing})
assert fp(read(P/'initial_memory_snapshot.json'))==fp(read(P/'final_memory_snapshot.json'))==frozen['content_sha256']
base={x['id']:x for x in read(P/'baseline_fixed43_paper_aligned_reference.json')['questions']};v1={x['id']:x for x in read(RESULTS/'20261027_o3_schema_memory_fixed43/scores.json')};v2={x['id']:x for x in read(RESULTS/'o3_schema_memory_fixed20_v2/run_01/scores.json')}
metrics={'n':43,'strict_correct':int(sum(x['strict_score'] for x in rows)),'strict_accuracy_pct':100*statistics.mean(x['strict_score'] for x in rows),'f1_partial_quality_pct':100*statistics.mean(x['conservative_f1_only'] for x in rows),'expanded_paper_aligned_proxy_pct':100*statistics.mean(x['paper_aligned_proxy'] for x in rows),'time':{'total_s':sum(x['elapsed_s'] for x in attempts),'mean_s':statistics.mean(x['elapsed_s'] for x in attempts),'median_s':statistics.median(x['elapsed_s'] for x in attempts),'note':'Question request time only; excludes history preparation, grading and packaging.'},'correct_to_wrong':[x['id'] for x in rows if base[x['id']]['strict_score'] and not x['strict_score']],'wrong_to_correct':[x['id'] for x in rows if not base[x['id']]['strict_score'] and x['strict_score']]};write(P/'final_metrics.json',metrics)
write(P/'paired_comparison.json',[{'id':x['id'],'domain':x['domain'],'no_memory_strict':base[x['id']]['strict_score'],'first_fixed_strict':v1[x['id']]['strict_score'],'v2_fixed_strict':v2[x['id']]['strict_score'],'schema_strict':x['strict_score'],'no_memory_f1_partial':base[x['id']]['conservative_f1_only'],'schema_f1_partial':x['conservative_f1_only'],'no_memory_proxy':base[x['id']]['paper_aligned_proxy'],'schema_proxy':x['paper_aligned_proxy']} for x in rows])
write(P/'final_verification.json',{'all_passed':True,'all43_completed_and_scored':True,'fixed20_memory_unchanged':True,'memory_fingerprint':frozen['content_sha256'],'missing_required_logs':0,'retrieval_context_checks':checks,'selected_attempts_file':'selected_attempts.json'})
write(P/'billing_stop_status.json',{'state':'complete_without_pending_infrastructure_errors','time_utc':datetime.now(timezone.utc).isoformat(),'selected_attempts':selected,'note':'Only populated after all selected attempts complete; see individual attempts for actual error history.'})
lines=['# o3 Frozen Schema Memory v3 completed','',f"Strict: {metrics['strict_correct']}/43 ({metrics['strict_accuracy_pct']:.2f}%). Conservative list-F1 partial: {metrics['f1_partial_quality_pct']:.2f}%. Extended proxy: {metrics['expanded_paper_aligned_proxy_pct']:.2f}%.",'','Same original curated frozen20 restored before evaluation. Model o3-2025-04-16, 43 original questions in the same order, fresh sessions, Schema retrieval ON, Knowledge Store OFF, evaluation saves OFF. Initial histories:13 first-turn accepted and7 corrected,27 original preparation requests.','',f"Memory content verified before and after all43 selected questions. Content fingerprint: {frozen['content_sha256']}.",'','All previous core files and the added memory audit files retained. Model-private reasoning is unavailable; execution tables use original bounded previews.','',f"Summed request duration {metrics['time']['total_s']/60:.2f} minutes; excludes preparation, grading and packaging.",'','Existing first fixed and v2 data are not overwritten. selected_attempts.json determines final scoring. Raw logs may include any infrastructure failures, which must not be mistaken for independent experiment runs.']
(P/'final_report.md').write_text('\n'.join(lines)+'\n')
archive=P/'schema memory.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for p in sorted(P.rglob('*')):
  if p.is_file() and p!=archive and '__pycache__' not in p.parts and not p.name.endswith('.zip'):z.write(p,str(Path(P.name)/p.relative_to(P)))
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print('v3 final metrics/report/verification/paired comparison and ZIP saved.',flush=True)
