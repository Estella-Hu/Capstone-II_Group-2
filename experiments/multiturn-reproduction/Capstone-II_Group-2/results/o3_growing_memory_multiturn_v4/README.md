# Growing Memory 멀티턴 v4

Growing Memory v2 프로토콜의 독립 반복 실행. 비교 대상은 [No Memory v3](../o3_no_memory_multiturn_v3/README.md)이며, EVAL 20문제 순서가 일치한다.

`plan.json`에 예정 설정을 기록했고, v2의 TRAIN/EVAL 매니페스트와 순서 파일을 고정했다. `workspaces/`와 PostgreSQL의 `pneuma_growing_multiturn_v4`는 이 실행 전용이다. 채점과 메모리 검증은 v3에서 사용한 Claude CLI 2.1.322와 Sonnet 4.6을 사용한다.

`after_v3.py`는 v3의 완료 기록, 점수, 턴별 로그와 메모리 스냅샷을 검사한다. 검사를 통과하면 `launch.py`를 실행해 v4 DB 및 백엔드를 초기화하고, 메모리 0건 확인 후 TRAIN과 EVAL을 시작한다. 단계는 `handoff_status.json`과 `handoff.log`에서 확인할 수 있다. 검사 결과는 `v3_completion_audit.json`과 `completion_audit.json`에 기록한다.

공통 실행 순서와 검증 기준은 [v3·v4 실행 계획](../../../multiturn/GROWING_MEMORY_V3_V4.md)을 따른다.
