# Growing Memory 멀티턴 v3

Growing Memory v2 프로토콜의 독립 반복 실행. 비교 대상은 [No Memory v2](../o3_no_memory_multiturn_v2/README.md)이며, EVAL 20문제 순서가 일치한다.

`plan.json`에 예정 설정을 기록했고, v2의 TRAIN/EVAL 매니페스트와 순서 파일을 고정했다. `workspaces/`와 PostgreSQL의 `pneuma_growing_multiturn_v3`는 이 실행 전용이다. Claude 검증과 채점은 v2와 동일한 2.1.322 CLI를 `runtime/bin/`에서 사용한다.

capstone 루트에서 아래 런처를 실행한다. 런처는 전용 DB 및 백엔드를 준비하고 초기 상태를 확인한 뒤 TRAIN → EVAL 순서로 실행한다. 진행 상태는 `status.json`, 초기 메모리 상태는 `initial_memory_snapshot.json`에 기록한다.

```bash
pneuma-seeker-untouched/.venv/bin/python -B -u Capstone-II_Group-2/results/o3_growing_memory_multiturn_v3/launch.py
```

공통 실행 순서와 검증 기준은 [v3·v4 실행 계획](../../../multiturn/GROWING_MEMORY_V3_V4.md)을 따른다.
