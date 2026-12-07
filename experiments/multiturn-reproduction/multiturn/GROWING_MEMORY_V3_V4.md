# Growing Memory 멀티턴 v3·v4 실행 계획

## 실험 구성

- [v3](../Capstone-II_Group-2/results/o3_growing_memory_multiturn_v3/README.md)와 [v4](../Capstone-II_Group-2/results/o3_growing_memory_multiturn_v4/README.md)는 완료된 Growing Memory v2의 독립 반복으로 계획했다. 같은 EVAL 순서의 No Memory v2와 v3를 각각 대응시킨다.
- 두 버전 모두 처음부터 자기 TRAIN을 수행한다. TRAIN 12문제의 122개 프롬프트를 한 번씩 끝까지 실행한 뒤 EVAL 20문제를 한 번씩 실행한다. 문제마다 새 채팅을 만들고 한 문제 안에서는 같은 채팅을 사용한다. EVAL은 첫 정답에서 멈춘다.
- Growing v2와 동일하게 TRAIN과 EVAL 모두 스키마 메모리 조회와 검증 기반 저장을 켠다. variant C는 같은 도메인, 다른 채팅의 검증된 기록을 최대 3개 조회한다. Claude 저장 검증에는 현재 턴 근거를 사용하며 정답표와 후속 프롬프트는 제외한다. 답안 추출은 별도 Claude 호출로 수행하고 정답은 deterministic matcher로 판정한다.
- 공통 조건은 Pneuma `o3-2025-04-16`, Materializer 출력 한도 2,500, 턴 제한 1,500초, 고정된 도메인 전체 데이터다. `archeology-hard-2`는 기존 재현 값 37.95%를 적용한다.

## 초기화 및 실행

1. **오프라인 초기화 완료.** 두 폴더에 계획, TRAIN/EVAL 매니페스트와 순서, 전용 작업공간을 준비했다. 벤치마크 입력과 도메인 DB의 SHA-256을 v2 기록과 대조했고, 각 No Memory 비교 실행과 EVAL 순서가 일치함을 확인했다.
2. **전용 실행 환경 구성.** v2의 런처·러너·백엔드에 버전별 결과 경로, 작업공간, 포트, PostgreSQL DB 설정을 연결한다. 현재 v2 코드는 v2 경로와 DB 설정을 직접 사용하므로 신규 실행에 그대로 사용하면 기존 결과나 DB에 접근할 수 있다. 새 DB에는 필요한 테이블 구조만 준비하고 스키마 메모리, 검증 기록, 대화·평가 행의 시작 상태를 확인한다. 그 확인 결과를 `reset_receipt.json`과 `initial_memory_snapshot.json`에 기록한다.
3. **TRAIN 전에 저장·조회 점검.** 별도 테스트 상태에서 기존 v1 복구 사례를 재현한다. 검증 PASS, 실제 저장 ID, 다른 채팅에서의 조회, Conductor 프롬프트 주입, 동일 채팅 제외를 차례로 확인한다. 완료된 턴과 검증에 사용한 실행 근거의 연결 및 Claude 판정 파싱을 확인한다. 본 실행은 전용 DB에서 메모리 0건을 다시 확인한 뒤 시작한다.
4. **v3 실행 후 v4 실행.** TRAIN 종료 시 처리한 12문제와 122턴, 첫 저장 기록 및 메모리 스냅샷을 확인한다. 저장 0건이면 검증 및 저장 경로를 진단하고 EVAL 진입을 보류한다. 정상 종료하면 해당 버전에서 얻은 메모리 상태로 EVAL을 진행한다. 출력 한도 오류는 해당 ladder 턴의 실패로 기록하고 다음 턴으로 진행한다. 인프라 오류는 누락 상태를 확인하고, 완료 응답이 디스크에 있으면 검증이나 채점부터 재개한다.
5. **완료 및 비교.** 버전별 완료 기록, EVAL 20개 점수, 로그 누락 여부, 초기·TRAIN 종료·최종 메모리 스냅샷을 확인한다. 대응 No Memory 결과와 문제 ID로 짝지어 정답률, 실제 입력 턴 수, 양쪽에서 정답인 문제의 첫 정답 턴을 비교한다. 재전송 요청 수는 별도 집계한다.

## 이전 기록

- [멀티턴 실행 기록과 비교 방식](EXPERIMENT_RUNBOOK.md)
- [Growing v1 실패 원인과 복구 점검](../Capstone-II_Group-2/results/o3_growing_memory_multiturn_v1_fail/RESTART_PLAN.md)
- [Growing v2 실행 결과](../Capstone-II_Group-2/results/o3_growing_memory_multiturn_v2/summary.md)
