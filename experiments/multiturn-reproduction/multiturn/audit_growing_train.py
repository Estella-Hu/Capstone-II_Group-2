"""Offline audit of saved TRAIN evidence. No model calls or database writes."""
import collections,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
TEAM=ROOT/'Capstone-II_Group-2'
OUT=TEAM/'results/o3_growing_memory_multiturn_v1'
sys.path[:0]=[str(TEAM),str(ROOT/'pneuma-seeker-untouched/src')]
from backend.schema_validation import Verdict,CHECKS
def read(p):return json.loads(p.read_text())
def counts(values):return dict(collections.Counter(values))
def main():
    questions=read(ROOT/'multiturn/eval_set.json')['questions'];byid={q['id']:q for q in questions}
    rows=[]
    for folder in sorted((OUT/'injection/run_01').glob('*/turn_*')):
        if not (folder/'request.json').exists():continue
        req=read(folder/'request.json');qid=folder.parent.name;turn=int(folder.name.split('_')[-1]);q=byid[qid]
        a=read(folder/'attempt.json') if (folder/'attempt.json').exists() else {}
        sc=read(folder/'judge.json') if (folder/'judge.json').exists() else {}
        save=read(folder/'memory_save.json') if (folder/'memory_save.json').exists() else {}
        review=read(folder/'validation_review.json') if (folder/'validation_review.json').exists() else {}
        evidence=read(folder/'evidence.json') if (folder/'evidence.json').exists() else {}
        trace=evidence.get('execution_evidence',{});transcripts=trace.get('planning_transcripts',[])
        messages=[m for group in transcripts for m in group]
        marker=[m for m in messages if m.get('role')=='user' and m.get('content','').startswith('Executed S, which resulted in this output: ')]
        state=read(folder/'state.json').get('state',{}) if (folder/'state.json').exists() else {}
        ex=trace.get('executions',[])
        final_exec=[x for x in ex if isinstance(x.get('input'),dict) and x['input'].get('result_table_id')=='conductor_s_execution' and x.get('status')=='succeeded']
        exact=[x for x in final_exec if x['input'].get('code')==state.get('S')]
        result_path=folder/'execution_result.json'
        saved_bundle=read(folder/'validation_evidence.json') if (folder/'validation_evidence.json').exists() else {}
        r={'question_id':qid,'turn':turn,'path':str(folder.relative_to(OUT)),
          'prompt_matches_original':req['message']==q['rungs'][turn-1]['prompt'],
          'chat_id':req['chat_id'],'schema_requested':req.get('use_schema_memory'),
          'knowledge_requested':req.get('use_memory'),'plan_mode':req.get('plan_mode'),
          'server_status':a.get('server_status'),'judge_correct':sc.get('correct'),
          'committed':sc.get('committed'),'extracted':sc.get('extraction',{}).get('final_answer'),
          'save_status':save.get('status'),'validation_reason':review.get('reason'),
          'state_script_executed':state.get('is_S_executed'),
          'trace_execution_count':len(ex),'final_script_executions':len(final_exec),
          'final_script_exact_matches':len(exact),'execution_marker_count':len(marker),
          'execution_result_file':result_path.exists(),
          'assistant_exists':any(m.get('role')=='assistant' for m in (read(folder/'history.json')['messages'] if (folder/'history.json').exists() else [])),
          'candidate_evidence_present':bool(saved_bundle.get('evidence')),
          'schema_retrieved_count':len(evidence.get('memory_snapshot',{}).get('schema_memories') or []),
          'save_before_judge':(folder/'memory_save.json').stat().st_mtime <= (folder/'judge_request.json').stat().st_mtime if (folder/'memory_save.json').exists() and (folder/'judge_request.json').exists() else None}
        rows.append(r)
    perq=[]
    for q in [q for q in questions if q['split']=='train']:
        rs=sorted([r for r in rows if r['question_id']==q['id']],key=lambda r:r['turn']);judged=[r for r in rs if r['judge_correct'] is not None]
        perq.append({'id':q['id'],'expected_rungs':len(q['rungs']),'requested':len(rs),'judged':len(judged),'result_record':(OUT/'injection/run_01'/q['id']/'result.json').exists(),'first_correct':next((r['turn'] for r in rs if r['judge_correct']),None),'last_judged_correct':judged[-1]['judge_correct'] if judged else None,'save_outcomes':counts(r['save_status'] for r in rs if r['save_status']),'one_session':len({r['chat_id'] for r in rs})<=1,'rungs_sequential':[r['turn'] for r in rs]==list(range(1,len(rs)+1))})
    missing=[r for r in rows if r['validation_reason']=='Server execution output or final assistant answer is missing']
    diagnostic=OUT/'diagnostics/zero_memory/cli_2.json';parser={}
    if diagnostic.exists():
        raw=read(diagnostic);event=json.loads(raw['stdout']);text=event['result']
        try:Verdict.model_validate_json(text);strict='accepted'
        except ValueError as exc:strict=type(exc).__name__
        cleaned=text.strip()
        if cleaned.startswith('```') and cleaned.endswith('```'):
            cleaned=cleaned.split('\n',1)[1].rsplit('```',1)[0].strip()
        parsed=Verdict.model_validate_json(cleaned).model_dump()
        parser={'cli_exit_code':raw['returncode'],'cli_subtype':event.get('subtype'),'is_error':event.get('is_error'),'response_has_json_fence':text.strip().startswith('```json'),'current_strict_parser':strict,'after_fence_removal':parsed,'all_required_checks':set(parsed['checks'])==set(CHECKS),'note':'One diagnostic revalidation of saved evidence only; not proof every generic historical error has the same cause. No memory was inserted.'}
    report={'source':'Saved logs only; no agent reruns, no new judge/review calls, no memory changes.',
      'train_requested':len(rows),'train_judged':sum(r['judge_correct'] is not None for r in rows),'train_correct_turns':sum(r['judge_correct'] is True for r in rows),'completed_train_questions':sum(r['result_record'] for r in perq),'eval_started':any(OUT.glob('evaluation/run_*/*/attempt.json')) or any(OUT.glob('evaluation/run_*/*/turn_*/request.json')),
      'save_outcomes':counts(r['save_status'] for r in rows if r['save_status']),
      'validation_reasons':counts(r['validation_reason'] for r in rows if r['validation_reason']),
      'prompt_mismatches':[r['path'] for r in rows if not r['prompt_matches_original']],
      'unexpected_request_modes':[r['path'] for r in rows if not r['schema_requested'] or r['knowledge_requested'] or r['plan_mode']],
      'any_schema_retrieved':any(r['schema_retrieved_count'] for r in rows),
      'save_after_judge':[r['path'] for r in rows if r['save_before_judge'] is False],
      'missing_output_breakdown':{'n':len(missing),'assistant_present':sum(r['assistant_exists'] for r in missing),'state_executed':sum(bool(r['state_script_executed']) for r in missing),'saved_execution_result':sum(r['execution_result_file'] for r in missing),'with_final_script_trace':sum(r['final_script_executions']>0 for r in missing),'with_exact_script_trace':sum(r['final_script_exact_matches']>0 for r in missing),'with_required_marker':sum(r['execution_marker_count']>0 for r in missing)},
      'parser_reproduction':parser,'questions':perq,'turns':rows}
    dst=OUT/'diagnostics/train_audit';dst.mkdir(parents=True,exist_ok=True);(dst/'audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k not in ['turns','parser_reproduction']},ensure_ascii=False,indent=2))
    print('parser_reproduction',json.dumps({k:v for k,v in parser.items() if k!='after_fence_removal'},ensure_ascii=False))
if __name__=='__main__':main()
