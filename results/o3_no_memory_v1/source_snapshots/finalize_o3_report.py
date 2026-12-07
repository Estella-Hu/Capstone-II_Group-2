"""Read-only aggregation of saved first-attempt results; no API calls."""
import hashlib
import json
from pathlib import Path
import statistics
import subprocess

ROOT = Path(__file__).resolve().parents[2]
TEAM = ROOT / 'Capstone-II_Group-2'
OUT = TEAM / 'results/20261026_o3_original_no_memory_63'
UP = ROOT / 'pneuma-seeker-untouched'


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for c in iter(lambda:f.read(1024*1024),b''):
            h.update(c)
    return h.hexdigest()


def metrics(rows):
    t=[r['elapsed_s'] for r in rows]
    return dict(n=len(rows),correct=sum(r['correct'] for r in rows),
        accuracy=sum(r['correct'] for r in rows)/len(rows),
        completed=sum(r['status']=='completed' for r in rows),
        timeouts=sum(r['timeout'] for r in rows), failed=sum(r['status']!='completed' for r in rows),
        total_s=sum(t),mean_s=statistics.mean(t),median_s=statistics.median(t),
        min_s=min(t),max_s=max(t),stdev_s=statistics.stdev(t) if len(t)>1 else 0,
        input_tokens=sum(r.get('input_tokens') or 0 for r in rows),
        output_tokens=sum(r.get('output_tokens') or 0 for r in rows),
        t_recall=statistics.mean(r['t_recall'] for r in rows),
        t_precision=statistics.mean(r['t_precision'] for r in rows),
        retrieved_recall=statistics.mean(r['retrieved_recall'] for r in rows),
        lineage_unknown_tasks=sum(bool(r['unknown_prov_steps']) for r in rows),
        list_partial_other_strict_mean=statistics.mean(r['metrics'].get('f1',float(r['correct']))
                                                     if r['answer_type']=='list_exact' else float(r['correct']) for r in rows))


def main():
    rows=json.loads((OUT/'scores.json').read_text())
    manifest=json.loads((OUT/'manifest.json').read_text())['questions']
    assert len(rows)==63 and len({r['id'] for r in rows})==63
    assert {r['id'] for r in rows}=={q['id'] for q in manifest}
    assert sum(r['split']=='test' for r in rows)==43
    checks={}
    cfg=json.loads((OUT/'config.json').read_text())
    for rel,expected in cfg['hashes'].items():
        path=TEAM/rel if rel.startswith('harness/') else UP/rel
        checks[rel]=sha(path)==expected
    assert all(checks.values()),checks
    for r in rows:
        folder=OUT/'evaluation'/r['id']/'attempt_1'
        rec=json.loads((folder/'attempt.json').read_text())
        assert rec['memory_before']['memory_entries']==rec['memory_after']['memory_entries']==0
        req=json.loads((folder/'request.json').read_text())
        assert req['use_memory'] is False and req['plan_mode'] is False
        assert req['message']==next(q['query'] for q in manifest if q['id']==r['id'])
        if r['status']=='completed':
            assert rec['usage']['memory_context']=='skipped (use_memory=False for this turn)'
    report={}
    for label,subset in [('all63',rows),('comparison43',[r for r in rows if r['split']=='test'])]:
        report[label]=metrics(subset)
        report[label]['domains']={d:metrics([r for r in subset if r['domain']==d]) for d in ['legal','wildfire','environment']}
        report[label]['answer_types']={a:metrics([r for r in subset if r['answer_type']==a]) for a in sorted({r['answer_type'] for r in subset})}
    report['checks']={'all_input_and_source_hashes_match':all(checks.values()),'hash_checks':checks,
        '63_unique_first_attempts':True,'fixed_comparison_subset_43':True,'all_requests_match_original_queries':True,
        'memory_empty_before_and_after_every_task':True,'schema_memory_condition_run':False,
        'upstream_changed_paths':subprocess.check_output(['git','-C',str(UP),'diff','--name-only'],text=True).splitlines()}
    reported=[]
    for r in rows:
        rec=json.loads((OUT/'evaluation'/r['id']/'attempt_1/attempt.json').read_text())
        entries=[e for e in rec.get('profiling',{}).get('overall',[]) if e['component']=='Conductor']
        if entries:
            reported.append(dict(id=r['id'],domain=r['domain'],**entries[-1]))
    report['original_conductor_profiling']={
        'tasks_with_profile':len(reported),
        'mean_llm_s':statistics.mean(r['llm_s'] for r in reported) if reported else None,
        'mean_non_llm_s':statistics.mean(r['cpu_s'] for r in reported) if reported else None,
        'tasks':reported,
        'note':'Original overall Conductor profiling, not summed with nested Materializer timings.'}
    report['grading_usage']={kind:{key:sum(json.loads((OUT/'evaluation'/r['id']/'attempt_1/score.json').read_text()).get(kind,{}).get(key,0) for r in rows)
                                  for key in ['input','output']} for kind in ['extract_usage','judge_usage']}
    available_states=[]
    for r in rows:
        path=OUT/'evaluation'/r['id']/'attempt_1/state.json'
        if path.exists():
            available_states.append(json.loads(path.read_text()))
    report['execution_evidence']={
        'state_files':len(available_states),
        'e2e_script_files':sum((OUT/'evaluation'/r['id']/'attempt_1/e2e_script.txt').exists() for r in rows),
        'state_script_execution_flag_true':sum(s.get('state',{}).get('is_S_executed') is True for s in available_states),
        'no_definite_extracted_answer':sum(r['extracted'] is None for r in rows)}
    prior_dir=TEAM/'results/prior-model-single-turn'
    same_order=json.loads((prior_dir/'evaluation_order.json').read_text())==json.loads((OUT/'evaluation_order.json').read_text())
    same_scorer=sha(prior_dir/'source_snapshots/harness/score.py')==sha(TEAM/'harness/score.py')
    assert same_order and same_scorer
    report['checks']['same_execution_order_as_prior63']=same_order
    report['checks']['same_scorer_as_prior_snapshot']=same_scorer
    prior=json.loads((prior_dir/'scores.json').read_text())
    prior_test=[r for r in prior if r['split']=='test']
    current_test=[r for r in rows if r['split']=='test']
    assert {r['id'] for r in prior_test}=={r['id'] for r in current_test}
    previous={r['id']:r for r in prior_test}
    report['historical_reference43']={
        'model':'OpenAI 5 mini 2025 08 07','backend':'capstone with added runtime/policy',
        'n':43,'correct':sum(r['correct'] for r in prior_test),
        'mean_s':statistics.mean(r['elapsed_s'] for r in prior_test),
        'total_s':sum(r['elapsed_s'] for r in prior_test),
        'changed_wrong_to_correct':sum(r['correct'] and not previous[r['id']]['correct'] for r in current_test),
        'changed_correct_to_wrong':sum(not r['correct'] and previous[r['id']]['correct'] for r in current_test),
        'controlled_model_only_comparison':False}
    (OUT/'final_metrics.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    a,b=report['all63'],report['comparison43']
    def duration(s):
        seconds=int(round(s))
        return f'{seconds//3600} h {seconds%3600//60} min {seconds%60} sec'
    lines=['# Original Pneuma-Seeker with o3: No Memory evaluation','',
        'Model: `o3-2025-04-16`; original UI `http://localhost:3001`, backend port 8000.',
        'Schema Memory was not run. Both original memory switches, Web Search and Web Crawl were disabled.',
        'Original questions, one user turn per fresh chat, first attempts only, 25-minute hard task deadline.',
        'No capstone prompt policy, answer guard, or OpenAI 5 API adapter. Original source hashes verified unchanged.','',
        '| Metric | All 63 | Fixed comparison 43 |','|---|---:|---:|',
        f'| Correct answers | {a["correct"]}/63 | {b["correct"]}/43 |',
        f'| **Accuracy** | **{a["accuracy"]:.1%}** | **{b["accuracy"]:.1%}** |']
    for d in ['legal','wildfire','environment']:
        x,y=a['domains'][d],b['domains'][d]
        lines.append(f'| {d.title()} | {x["correct"]}/{x["n"]} · {x["accuracy"]:.1%} | {y["correct"]}/{y["n"]} · {y["accuracy"]:.1%} |')
    for name,key in [('Average time per question','mean_s'),('Median time per question','median_s'),('Longest question','max_s')]:
        lines.append(f'| {name} | {a[key]/60:.2f} min | {b[key]/60:.2f} min |')
    lines.append(f'| Total question processing time | {duration(a["total_s"])} | {duration(b["total_s"])} |')
    for name,key in [('Completed responses','completed'),('Timeouts','timeouts'),('Failed/incomplete','failed')]:
        lines.append(f'| {name} | {a[key]} | {b[key]} |')
    for name,key in [('Source-table recall','t_recall'),('Source-table precision','t_precision'),('Retrieval recall','retrieved_recall')]:
        lines.append(f'| {name} (macro mean) | {a[key]:.3f} | {b[key]:.3f} |')
    lines+=['','Time is measured from each chat request to the end of its response stream. Setup and scoring are excluded.',
        'The 43-question set is exactly the previous fixed comparison subset; the other 20 are not counted in that column.',
        'Primary accuracy uses unchanged team scoring: strict strings, numeric tolerances, list F1=1, and the existing paraphrase judge. This is not guaranteed identical to the paper evaluator.',
        'Some strict failures are naming, rounding, or percentage/fraction unit representation differences; see review_notes.md. No scores were silently changed.',
        f'Using partial F1 for lists only (all other primary decisions unchanged): all63 {a["list_partial_other_strict_mean"]:.2%}; comparison43 {b["list_partial_other_strict_mean"]:.2%}. This is supplemental, not claimed as a paper reproduction.','',
        '## Tokens and grading','',f'Agent component-log tokens: {a["input_tokens"]:,} input; {a["output_tokens"]:,} output.',
        f'Uncached $2/$8 per million rate estimate for these logged tokens: ${(a["input_tokens"]*2+a["output_tokens"]*8)/1e6:.2f}.',
        'Component-log accounting may omit calls or differ from provider billing; cache discounts and incomplete timeout usage are not reconciled. This is not an invoice.',
        'Extraction/judge usage is recorded separately in final_metrics.json. Raw responses and per-task score evidence are retained.','',
        '## Comparison limits','',
        'The earlier OpenAI 5 mini experiments used the capstone backend and its added single-turn policy/runtime changes. This original o3 run differs in both model and execution path; differences cannot be attributed solely to the model or memory.',
        'No new Schema Memory score exists for o3. Do not label previous OpenAI 5 mini Schema Memory results as a matched o3 comparison.','',
        '## Historical No Memory reference: same 43 questions','',
        '| Metric | Prior capstone OpenAI 5 mini | Original Pneuma o3 |','|---|---:|---:|',
        f'| Correct | {sum(r["correct"] for r in prior_test)}/43 | {b["correct"]}/43 |',
        f'| Accuracy | {sum(r["correct"] for r in prior_test)/43:.1%} | {b["accuracy"]:.1%} |',
        f'| Average time | {statistics.mean(r["elapsed_s"] for r in prior_test)/60:.2f} min | {b["mean_s"]/60:.2f} min |',
        f'| Total question time | {duration(sum(r["elapsed_s"] for r in prior_test))} | {duration(b["total_s"])} |',
        'Historical reference only: both model and application behavior changed. This does not isolate the effect of the model or memory.','',
        '## Per-question results','','| ID | Correct | Extracted | Gold | Minutes | Status |','|---|---|---|---|---:|---|']
    for r in rows:
        clean=lambda x:str(x).replace('|','/').replace('\n',' ')[:180]
        lines.append(f'| {r["id"]} | {r["correct"]} | {clean(r["extracted"])} | {clean(r["gold"])} | {r["elapsed_s"]/60:.2f} | {r["status"]} |')
    (OUT/'final_report.md').write_text('\n'.join(lines)+'\n')
    print(json.dumps({k:{x:report[k][x] for x in ['n','correct','accuracy','mean_s','total_s','timeouts']} for k in ['all63','comparison43']},indent=2))


if __name__=='__main__':
    main()
