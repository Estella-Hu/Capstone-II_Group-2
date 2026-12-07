# Pneuma 멀티턴 평가 계획과 실행 기록

2026-11-11~12에 완료한 두 실험의 재현·인수인계 문서. 작업 루트는 `capstone/`이다. 다음 세션에서는 이 문서와 각 결과 폴더의 `README.md`, `config.json`, `manifest.json`, `completion_receipt.json`을 함께 읽는다.

## 목적과 확정 계획

목표는 스키마 메모리가 **정답에 도달하는 데 필요한 사용자 프롬프트 수**를 줄이는지 보는 것이다. 같은 EVAL 문제를 조건 간 짝지어 정답률, 실제 사용자 턴 수, 첫 정답 턴을 비교한다.

| 항목 | No Memory | Growing Memory v2 |
|---|---|---|
| 시작 상태 | 기존 Pneuma, 장기 메모리 조회·저장 비활성화 | 백업 후 장기 메모리 0개에서 시작 |
| TRAIN | 생략 | 12문제 × 1회, 정답 여부와 관계없이 모든 ladder를 끝까지 실행 (122개 프롬프트) |
| EVAL | 20문제 × 1회 | 동일한 20문제와 순서 × 1회 |
| EVAL 중 메모리 | 조회·저장 없음 | TRAIN 메모리 조회, Claude 검증을 통과한 새 메모리 저장 |
| 결과 경로 | [o3_no_memory_multiturn_v1](../Capstone-II_Group-2/results/o3_no_memory_multiturn_v1/) | [o3_growing_memory_multiturn_v2](../Capstone-II_Group-2/results/o3_growing_memory_multiturn_v2/) |

원본 [벤치마크 README](README.md)의 기본안은 TRAIN 이후 메모리 동결과 조건당 3회 반복이다. 프로젝트에서 두 조건 모두 1회로 확정했고, Growing Memory에는 README의 선택 실험인 online memory를 적용했다. 기존 No Memory의 `run_01`을 보존해 이어서 완료했다. Growing의 질문 순서와 TRAIN/EVAL 경계는 메모리 상태에 영향을 주므로 `injection_order.json`과 `evaluation_order.json`을 보존한다. Growing v1은 메모리 저장 경로를 진단한 이력이며 최종 비교는 v2로 한다.

## 공통 실행 및 채점

- 입력은 [eval_set.json](eval_set.json)과 검토용 `pneuma_memory_eval_set.xlsx`에 있다. 총 32문제는 TRAIN 12개와 EVAL 20개로 나뉘며, 각 ladder에는 점차 구체화되는 10~11개 프롬프트가 있다.
- KramaBench 커밋 `b2e0d77540263f8b6119f977fe79a8c4386b5a02`의 도메인별 전체 데이터에 접근시켰다. `multiturn/datasets/`의 고정 데이터베이스를 사용했다. 원본 정밀도로 재현한 `archeology-hard-2` 채점값은 두 실험 모두 37.95%다. 원본 벤치마크 입력은 보존했다.
- 문제마다 새 채팅을 생성하고 한 문제의 프롬프트는 같은 채팅에 순서대로 보낸다. 추가 설명이 필요하거나 오답이면 다음 미리 작성된 프롬프트로 진행한다. EVAL은 첫 정답에서 멈추며, 미수렴의 `turns_to_convergence`는 ladder 길이 + 1로 기록한다. 이 값은 실제 입력 횟수에 포함하지 않는다.
- 두 조건 모두 Pneuma의 `o3-2025-04-16`, Materializer 출력 한도 2,500, 턴 제한 시간 1,500초를 사용했다. 새 실행 코드가 해당 턴의 답변 근거라면 실행 결과를 채점 입력에 포함한다.
- 응답에서 확정 답안을 추출하는 작업은 새 세션의 로컬 Claude CLI `claude-sonnet-4-6`가 맡고, 최종 정답 여부는 동일한 deterministic matcher가 판정한다. CLI의 기본 temperature를 사용했다. Claude의 채점 역할과 Growing의 저장 검증 역할은 별도 호출이다.

## Growing Memory의 저장·조회

1. 이전 장기 메모리를 승인받아 백업 후 초기화하고 `reset_receipt.json`과 `initial_memory_snapshot.json`으로 시작 상태를 확인했다. No Memory 실행 전에도 이전 테스트 대화와 PostgreSQL 평가·메모리 데이터를 백업 후 초기화했다. 이전 실험 결과 파일은 보존했다.
2. TRAIN은 전 ladder를 실행한다. 저장 후보는 완료된 실행에서 나온 현재 프롬프트, 서버가 기록한 대화, 스크립트와 스키마 및 실행 근거로 만든다. Claude `schema-admission-v2`가 채점 전에 검증하며 정답표나 다음 프롬프트는 받지 않는다. PASS는 저장하고 FAIL/PENDING은 검증 기록에 남긴다.
3. 스키마 메모리 variant C는 같은 도메인의 다른 채팅에서 검증된 기록을 최대 3개 조회한다. 기본 Knowledge Store와 자동 추출은 껐다. TRAIN 종료 시 저장된 메모리가 0개면 EVAL에 진입하지 않는다. EVAL 동안 저장·조회가 계속된다.
4. 메모리 경로를 점검할 때는 PASS 판정, 실제 저장 ID, 이후 별도 채팅의 조회 기록을 함께 대조한다. `validation_review.json`, `memory_save.json`, `memory_ops.json` 및 턴별 스냅샷을 사용한다.

## 실행 경로와 재개

아래는 **당시 실행 진입점**이다. 두 런처는 완료된 결과 경로를 직접 사용한다. 새 비교 실험을 시작할 때는 별도 결과 경로와 작업공간, 해당 실험 전용 DB 상태를 준비한 뒤 실행한다. 경로만 복사하면 코드의 고정 출력 경로는 바뀌지 않는다. 기존 실험을 조회할 때는 아래 명령을 실행할 필요가 없다.

```bash
# No Memory, 전용 백엔드 :8003
pneuma-seeker-untouched/.venv/bin/python Capstone-II_Group-2/results/o3_no_memory_multiturn_v1/start_backend.py
pneuma-seeker-untouched/.venv/bin/python multiturn/run_no_memory.py --runs 1

# Growing Memory v2, 전용 백엔드 :8005
pneuma-seeker-untouched/.venv/bin/python Capstone-II_Group-2/results/o3_growing_memory_multiturn_v2/start_backend.py
pneuma-seeker-untouched/.venv/bin/python multiturn/launch_growing_memory_v2.py
```

Growing v2는 위의 `launch_growing_memory_v2.py`를 사용한다. 결과 폴더 README의 예전 명령 블록에는 v1 런처 이름이 남아 있다. 실행 전 전용 백엔드 포트, PostgreSQL 상태, 실험에 사용하는 OpenAI 키의 o3 호출, 로컬 Claude 응답을 확인한다. 런처는 초기화 작업과 별개이며 기존 결과를 이어서 읽는다.

- 진행은 `status.json`, `worker.log`, 워커·백엔드 PID로 확인한다. `injection_complete.json`은 TRAIN 종료 기록이다. 최종 완료는 `phase=complete`, `completion_receipt.json`, EVAL 20개 점수와 로그 감사를 함께 확인한다.
- 확인된 출력 한도 오류는 해당 프롬프트를 실패로 기록하고 같은 채팅의 다음 프롬프트로 진행했다. 자동 재전송이나 출력 한도 변경은 하지 않았다. 다른 인프라 실패는 멈춰서 확인한다. 응답이 이미 저장된 경우에는 그 응답에서 채점 또는 저장 검증만 재개한다.
- Growing v2의 409는 수행된 응답을 유지하고, 최신 완료 턴과 일치하는 서버 측 실행 근거를 검증하도록 처리했다. 개별 Claude 검사에서 나온 PENDING은 UNKNOWN으로 정규화했다. 상세 기록은 Growing v2의 `recovery/turn07/`과 `recovery/verdict_parse/`에 있다.
- OpenAI 429 `credit_balance_exhausted`로 중단된 턴은 사용자 요청이 있을 때만 재전송했다. 기존 기록을 `recovery/`에 보존하고 같은 채팅의 서버 턴 번호와 ladder 번호 차이를 명시했다. EVAL `environment-easy-3`의 2번째 프롬프트는 두 번 재전송됐다. 두 추가 요청은 아래 채점 기준 턴 집계에서 제외했다.
- 집계는 `scores.csv`, 원시 기록은 `raw.jsonl`과 `pneuma_turns.jsonl`, 턴별 증거는 `injection/run_01/`과 `evaluation/run_01/`에 있다. 공유할 때는 턴별 redacted 로그를 사용한다. `backend.private.log`는 인증 흔적이 있을 수 있다.

## 최종 결과와 비교 방법

| 같은 EVAL 20문제 | No Memory | Growing Memory v2 |
|---|---:|---:|
| 제한 턴 내 정답 | 12 (60%) | 15 (75%) |
| 미수렴 | 8 | 5 |
| 채점 집계에 포함된 사용자 프롬프트 | 136 | 113 |
| 문제당 프롬프트 | 6.80 | 5.65 |
| 두 조건 모두 맞힌 11문제의 첫 정답까지 평균 턴 | 4.55 | 4.45 |

Growing은 채점 집계 기준으로 23턴(16.9%)을 줄였고 3문제를 더 맞혔다. Growing에서만 해결한 4문제가 29턴을 줄였고, No Memory에서만 해결한 1문제는 Growing이 7턴 더 썼다. 둘 다 맞힌 11문제의 순감소는 1턴이다. 각 조건은 한 번씩 실행했으므로 이 수치는 해당 실행의 관측 결과로 보고한다. 채점 집계의 113턴에 크레딧 오류로 재전송된 두 요청을 더하면 115회다.

Growing 스키마 메모리는 초기 0개, TRAIN 종료 65개, EVAL 종료 133개였다. Claude 저장 검증은 TRAIN에서 PASS 65 / FAIL 20 / PENDING 6, EVAL에서 PASS 68 / FAIL 21 / PENDING 6이었다. `logging_audit.json`의 필수 기록 확인 범위는 No Memory 136턴과 Growing TRAIN+EVAL 235턴이다. 두 파일 모두 이 범위에서 누락이 없었다.

후속 비교는 두 `scores.csv`를 `question_id`로 조인하고 `run=1`인 EVAL 20개가 일치하는지 확인한다. 정답률은 `censored=false`의 비율이다. 사용자 상호작용 비용은 기록된 ladder 프롬프트 수로 집계하고, 재전송 요청을 포함하는 경우 별도로 명시한다. 첫 정답까지의 속도를 직접 비교할 때는 두 조건 모두 정답인 문제를 동일하게 짝짓는다.
