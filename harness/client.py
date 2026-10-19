"""Minimal client for the Pneuma-Seeker backend: login, send chat (parse NDJSON), fetch state / e2e script, aggregate tokens.

Credentials are read from pneuma-seeker/.env (ADMIN_EMAIL / ADMIN_PASSWORD); the token is cached in memory only, never written to disk or printed.

Token usage: the backend log (main.out) writes, at the end of each turn,
  `[Conductor] [OVERALL PROFILING] Total Input tokens: N, Total Output tokens: M`
one line per component (Conductor, Materializer); this client parses them per component and sums.
Check (2026-10-11 single-question smoke test): Conductor input of 37,912 matches the OpenAI dashboard; Materializer has a further 5,170 input,
whether the dashboard includes it (unverified), needs another reconciliation. Other calls such as Context Extraction are not in these logs (unverified).
Approach: record the log file byte offset before sending chat, then parse only the newly added part afterwards. Requires running one chat at a time (serial).
"""
import json
import re
import time
import uuid
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LOG = ROOT / "main.out"
_OVERALL = re.compile(r"\[(\w+)\] \[OVERALL PROFILING\] Total Input tokens: (\d+), Total Output tokens: (\d+)")
_MEM_CTX = re.compile(r"Memory context: (.*)")


def _read_env() -> dict:
    from dotenv import dotenv_values
    path = ROOT / ".env"
    if not path.exists():
        path = ROOT / "pneuma-seeker" / ".env"
    return dotenv_values(path)



class PneumaClient:
    def __init__(self, base_url: str = "http://localhost:8001", log_path: Path = DEFAULT_LOG):
        self.base = base_url.rstrip("/")
        self.log_path = Path(log_path)
        self._token: str | None = None

    # ---- login (cache token; re-login once automatically on 401)
    def _login(self) -> str:
        env = _read_env()
        r = requests.post(f"{self.base}/api/auth/login", timeout=30,
                          json={"email": env["ADMIN_EMAIL"], "password": env["ADMIN_PASSWORD"]})
        r.raise_for_status()
        self._token = r.json()["access_token"]
        return self._token

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self._token or self._login()}"}

    def _get(self, path: str, **kw):
        r = requests.get(f"{self.base}{path}", headers=self._headers(), timeout=kw.pop("timeout", 60), **kw)
        if r.status_code == 401:
            self._login()
            r = requests.get(f"{self.base}{path}", headers=self._headers(), timeout=60, **kw)
        r.raise_for_status()
        return r.json()

    # ---- token aggregation from log
    def _log_offset(self) -> int:
        return self.log_path.stat().st_size if self.log_path.exists() else 0

    def usage_since(self, offset: int, wait_s: float = 10.0) -> dict:
        """Parse the log after offset; the Conductor OVERALL line may be written only after done, so wait up to wait_s seconds."""
        if not self.log_path.exists():
            return {"input_tokens": None, "output_tokens": None, "by_component": {},
                    "memory_context": None, "available": False}
        deadline = time.time() + wait_s
        while True:
            with open(self.log_path, "rb") as f:
                f.seek(offset)
                text = f.read().decode("utf-8", errors="replace")
            m = _OVERALL.findall(text)
            if ("Conductor" in {c for c, _, _ in m}) or time.time() >= deadline:
                break
            time.sleep(1)
        mem = _MEM_CTX.findall(text)
        by = {}
        for comp, i, o in m:
            d = by.setdefault(comp, {"input_tokens": 0, "output_tokens": 0})
            d["input_tokens"] += int(i)
            d["output_tokens"] += int(o)
        return {
            "input_tokens": sum(d["input_tokens"] for d in by.values()),
            "output_tokens": sum(d["output_tokens"] for d in by.values()),
            "by_component": by,
            "memory_context": mem[-1].strip() if mem else None,
        }

    # ---- send chat
    def chat(self, dataset_name: str, message: str, chat_id: str | None = None,
             use_memory: bool = False, plan_mode: bool = False, timeout_s: int = 900,
             experiment_run_id: str | None = None, task_id: str | None = None) -> dict:
        """Send one turn and wait until done. Returns {chat_id, lines, assistant_text, plan_text, elapsed_s, usage, finished}.

        lines holds the full JSON of every line in the stream (including log / heartbeat / plan / assistant / done).
        """
        if experiment_run_id and not task_id:
            raise ValueError("task_id is required for experimental chat")
        chat_id = chat_id if experiment_run_id else chat_id or f"c-{uuid.uuid4().hex[:12]}"
        path = f"/api/experiments/runs/{experiment_run_id}/chat" if experiment_run_id else "/api/chat/"
        payload = ({"chat_id": chat_id, "task_id": task_id, "message": message, "plan_mode": plan_mode}
                   if experiment_run_id else {"chat_id": chat_id, "dataset_name": dataset_name, "message": message,
                                              "use_memory": use_memory, "plan_mode": plan_mode})
        experiment_turn_id = None
        conversation_turn_id = None
        offset = self._log_offset()
        t0 = time.time()
        lines, finished = [], False
        with requests.post(
            f"{self.base}{path}", headers=self._headers(), stream=True, timeout=(30, timeout_s),
            json=payload,
        ) as r:
            r.raise_for_status()
            for raw in r.iter_lines(decode_unicode=True):
                if not raw or not raw.strip():
                    continue
                try:
                    obj = json.loads(raw)
                except json.JSONDecodeError:
                    obj = {"sender": "unparsed", "text": raw, "time_stamp": None}
                lines.append(obj)
                if obj.get("sender") in ("experiment", "conversation_log"):
                    conversation_turn_id = obj["turn_id"]
                    chat_id = obj["chat_id"]
                if obj.get("sender") == "experiment":
                    chat_id = obj["chat_id"]
                    experiment_turn_id = obj["turn_id"]
                if obj.get("sender") == "done":
                    finished = True
                    if not experiment_run_id and not conversation_turn_id:
                        break
                if time.time() - t0 > timeout_s:
                    break
        elapsed = time.time() - t0
        asst = [o["text"] for o in lines if o.get("sender") == "assistant"]
        plans = [o["text"] for o in lines if o.get("sender") == "plan"]
        return {
            "chat_id": chat_id, "lines": lines, "finished": finished,
            "conversation_turn_id": conversation_turn_id,
            "experiment_run_id": experiment_run_id, "experiment_turn_id": experiment_turn_id,
            "assistant_text": asst[-1] if asst else "", "all_assistant": asst,
            "plan_text": plans[-1] if plans else "", "elapsed_s": round(elapsed, 2),
            "usage": self.usage_since(offset),
        }

    # ---- fetch state
    def get_state(self, chat_id: str) -> dict:
        return self._get(f"/api/chat/state/{chat_id}")

    def get_e2e_script(self, chat_id: str) -> str:
        """The full Python script generated by the Materializer (plain text, not JSON)."""
        r = requests.get(f"{self.base}/api/chat/e2e_script/{chat_id}", headers=self._headers(), timeout=60)
        r.raise_for_status()
        return r.text

    def dataset_tables(self, dataset_name: str) -> list[str]:
        return self._get(f"/api/chat/dataset_tables/{dataset_name}")["tables"]

    def create_experiment(self, condition: str, domain: str, settings: dict | None = None, max_turns: int = 15) -> dict:
        response = requests.post(f"{self.base}/api/experiments/runs",headers=self._headers(),timeout=30,
                                 json={"condition":condition,"domain":domain,"max_turns":max_turns,"settings":settings or {}})
        response.raise_for_status()
        return response.json()

    def experiment_turn(self, turn_id: str) -> dict:
        return self._get(f"/api/experiments/turns/{turn_id}")

    def evaluate_experiment_turn(self, turn_id: str, evaluation: dict) -> dict:
        response = requests.post(f"{self.base}/api/experiments/turns/{turn_id}/evaluations",headers=self._headers(),
                                 timeout=30,json=evaluation)
        response.raise_for_status()
        return response.json()
