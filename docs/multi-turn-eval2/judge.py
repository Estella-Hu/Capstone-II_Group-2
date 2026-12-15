"""
Stop-condition judge for the Pneuma memory evaluation set.

After every turn:
  1. EXTRACT: an LLM reads the agent's reply and returns the single final answer the agent
     committed to (or says it didn't commit). Use build_extraction_prompt() with any LLM.
  2. MATCH: match(extracted, spec) compares it to the gold deterministically.
  3. STOP when committed AND matched -> turns_to_convergence = this rung number.
     If the ladder runs out, record as censored (len(rungs) + 1).

Splitting the two steps keeps the LLM away from the correctness decision: the judge only
reads what the agent said; the matcher decides whether it is right.

For Pneuma-Seeker: if the turn produces a state (schemas/SQL) rather than a stated answer,
execute it first and pass the result text in as part of agent_output.
"""
import json, re, unicodedata

# ----------------------------------------------------------------------------- extraction
EXTRACTION_PROMPT = """You are grading one turn of a data-analysis conversation. Do NOT solve the question yourself and do NOT judge correctness.

Question being asked (fully explicit version, for context only):
{question}

Expected answer TYPE: {atype}
Answer semantics: {meaning}

Agent's reply this turn:
<<<
{agent_output}
>>>

Decide:
- committed: true only if the reply states ONE final answer to the question. false if it only asks a clarifying question, gives a plan/code/SQL without a result, lists several candidate answers without choosing one, or answers a different question.
- final_answer: the committed answer, normalised to the expected type:
    numeric/integer -> a number (keep all digits the agent gave; if the agent wrote a percent like "5.14%", return 5.14 and set is_percent true)
    string -> the name exactly as the agent wrote it
    list -> a JSON array of the items the agent gave as its answer
    boolean -> true or false, mapping the agent's wording using the answer semantics above
    composite -> a JSON array with one entry per part, in the order given by the answer semantics/type above
  null if not committed.

Return ONLY JSON: {{"committed": true|false, "final_answer": ..., "is_percent": true|false, "reason": "<one sentence>"}}"""


def _describe_type(spec):
    if spec["type"] == "list":
        return f"list of {spec['element']}"
    if spec["type"] == "composite":
        parts = ", ".join(f"{f['name']} ({_describe_type(f)})" for f in spec["fields"])
        return f"composite: [{parts}]"
    return spec["type"]


def build_extraction_prompt(question_text, agent_output, spec):
    return EXTRACTION_PROMPT.format(question=question_text, atype=_describe_type(spec),
                                    meaning=spec.get("meaning", ""), agent_output=agent_output)


def parse_extraction(text):
    text = re.sub(r"```(json)?", "", text).strip()
    return json.loads(text[text.find("{"): text.rfind("}") + 1])

# ----------------------------------------------------------------------------- matching
def _norm(s):
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _to_number(x):
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x), False
    m = re.search(r"-?\d[\d,]*\.?\d*(?:[eE]-?\d+)?", str(x))
    if not m:
        return None
    return float(m.group(0).replace(",", "")), "%" in str(x)


def _num_ok(x, gold, spec):
    if "sig_figs" in spec:                      # precision relative to the gold's magnitude
        import math
        if gold == 0:
            return x == 0
        exp = math.floor(math.log10(abs(gold)))
        tol = 0.5 * 10 ** (exp - spec["sig_figs"] + 1)
        return abs(x - gold) <= tol * (1 + 1e-9)
    d = spec["decimals"]                        # negative decimals = round to tens/thousands
    return abs(x - gold) <= 0.5 * 10 ** (-d) + 1e-12


def match_numeric(ans, spec, is_percent=False):
    parsed = _to_number(ans)
    if parsed is None:
        return False
    x, pct_sign = parsed
    golds = [spec["value"]] + spec.get("alt_values", [])
    cands = [x]
    if spec.get("percent"):
        cands += [x * 100]          # fraction given for a percent question
    if spec.get("allow_sign_flip"):
        cands += [-c for c in cands]
    return any(_num_ok(c, g, spec) for c in cands for g in golds)


def match_integer(ans, spec):
    parsed = _to_number(ans)
    return parsed is not None and float(parsed[0]).is_integer() and int(parsed[0]) == spec["value"]


def _string_ok(ans, canonical, aliases):
    return _norm(ans) in {_norm(canonical)} | {_norm(a) for a in aliases}


def match_string(ans, spec):
    return _string_ok(ans, spec["value"], spec.get("aliases", []))


def _split_list(ans):
    if isinstance(ans, list):
        return ans
    return [p for p in re.split(r",|;|\band\b|\n", str(ans).strip("[]")) if p.strip()]


def match_list(ans, spec):
    items = _split_list(ans)
    gold = spec["value"]
    if len(items) != len(gold):
        return False
    used = set()
    for it in items:
        hit = None
        for i, g in enumerate(gold):
            if i in used:
                continue
            ok = (match_integer(it, {"value": g}) if spec["element"] == "integer"
                  else _string_ok(it, g, spec.get("aliases", {}).get(g, [])))
            if ok:
                hit = i; break
        if hit is None:
            return False
        used.add(hit)
    return len(used) == len(gold)


def match_boolean(ans, spec):
    if isinstance(ans, bool):
        return ans == spec["value"]
    a = _norm(ans)
    if a in {"true", "yes"}: return spec["value"] is True
    if a in {"false", "no"}: return spec["value"] is False
    return False


def match_composite(ans, spec):
    fields = spec["fields"]
    if isinstance(ans, dict):
        ans = [ans.get(f["name"]) for f in fields]
    if isinstance(ans, str):
        try:
            ans = json.loads(ans)
        except Exception:
            ans = _split_list(ans)
    if not isinstance(ans, (list, tuple)) or len(ans) != len(fields):
        return False
    return all(match(a, f) for a, f in zip(ans, fields))


def match(ans, spec, is_percent=False):
    if ans is None:
        return False
    if spec["type"] == "composite":
        return match_composite(ans, spec)
    return {"numeric": lambda: match_numeric(ans, spec, is_percent), "integer": lambda: match_integer(ans, spec),
            "string": lambda: match_string(ans, spec), "list": lambda: match_list(ans, spec),
            "boolean": lambda: match_boolean(ans, spec)}[spec["type"]]()


def gold_value(spec):
    """The canonical gold answer in the shape match() expects (composites -> ordered list)."""
    return [gold_value(f) for f in spec["fields"]] if spec["type"] == "composite" else spec["value"]


def judge_turn(extraction, spec):
    """extraction = parsed JSON from the extraction LLM. Returns (stop, correct, committed)."""
    committed = bool(extraction.get("committed"))
    correct = committed and match(extraction.get("final_answer"), spec, extraction.get("is_percent", False))
    return correct, correct, committed


# ----------------------------------------------------------------------------- example loop
def run_question(q, send_to_agent, call_llm):
    """q: one entry from eval_set.json['questions'].
    send_to_agent(prompt) -> agent reply text (same session across rungs).
    call_llm(prompt) -> judge reply text.
    Returns a per-question record for Results_Template."""
    spec, log = q["acceptance"], []
    final_q = q["rungs"][-1]["prompt"]
    for r in q["rungs"]:
        reply = send_to_agent(r["prompt"])
        ext = parse_extraction(call_llm(build_extraction_prompt(final_q, reply, spec)))
        stop, correct, committed = judge_turn(ext, spec)
        log.append({"turn": r["turn"], "committed": committed, "correct": correct, "answer": ext.get("final_answer")})
        if stop:
            return {"id": q["id"], "turns_to_convergence": r["turn"], "censored": False, "log": log}
    return {"id": q["id"], "turns_to_convergence": len(q["rungs"]) + 1, "censored": True, "log": log}


if __name__ == "__main__":
    # Self-test: every gold must match its own spec; known near-misses must not.
    data = json.load(open("eval_set.json"))
    for q in data["questions"]:
        s = q["acceptance"]
        assert match(gold_value(s), s), q["id"]
    S = {q["id"]: q["acceptance"] for q in data["questions"]}
    t = [  # (id, answer, expected)
        ("environment-easy-6", "5.14%", True), ("environment-easy-6", 0.0514, True), ("environment-easy-6", 5.1412, True),
        ("environment-easy-6", 5.24, False), ("environment-easy-6", "4.98", False),
        ("environment-easy-4", 85.7, True), ("environment-easy-4", 0.857, True), ("environment-easy-4", 84.4, False),
        ("environment-hard-7", -10.87, True), ("environment-hard-7", 10.874744, True),
        ("archeology-hard-1", 8615.3619, True), ("archeology-hard-1", 8327.94, False),
        ("archeology-hard-9", 0.0156484, True), ("archeology-hard-9", 0.0157, False),
        ("archeology-hard-7", 274, True), ("archeology-hard-7", "274 cities", True), ("archeology-hard-7", 273, False),
        ("archeology-easy-6", "sao paulo", True), ("archeology-easy-6", "Rio de Janeiro", False),
        ("environment-hard-15", "Damon Pond Beach", True), ("environment-hard-12", "Wollaston", True),
        ("environment-hard-9", ["City Point", "Castle Island Beach", "Pleasure Bay Beach"], True),
        ("environment-hard-9", ["City Point", "Pleasure Bay"], False),
        ("environment-hard-9", "Pleasure Bay Beach, Castle Island Beach, City Point Beach, Tenean Beach", False),
        ("environment-hard-20", "Forest Street Beach, Bucks Creek and Pleasant Street", True),
        ("environment-easy-2", [2023, 2003, 2011, 2015, 2018, 2020, 2021, 2022], True),
        ("environment-easy-2", [2003, 2011, 2015, 2018, 2020, 2021, 2022], False),
        ("environment-hard-19", False, True), ("environment-hard-19", "no", True), ("environment-hard-19", True, False),
        ("environment-hard-18", "True", True),
        ("astronomy-easy-3", 7.95e-13, True), ("astronomy-easy-3", 7.9512e-13, True), ("astronomy-easy-3", 8.01e-13, False),
        ("astronomy-hard-8", [6.16549e-07, 5.12061e-07], True), ("astronomy-hard-8", [5.1206e-07, 6.1655e-07], False),
        ("astronomy-hard-10", ["Proton flux >30 MeV", -0.193], True), ("astronomy-hard-10", ["Kp_index", -0.193], False),
        ("astronomy-easy-4", {"period_years": 11.2, "maximum_years": [1968, 1979, 1989, 2000, 2014], "minimum_years": [1964, 1976, 1986, 1996, 2008]}, True),
        ("astronomy-easy-4", [10.0, [1968, 1979, 1989, 2000, 2014], [1964, 1976, 1986, 1996, 2008]], False),
        ("astronomy-easy-6", [0.0193, -0.0020], True), ("astronomy-easy-6", [-0.002, 0.0193], False),
        ("legal-hard-18", 91029, True), ("legal-hard-18", 92000, False), ("legal-easy-20", "40%", True), ("legal-easy-20", 0.4004, True),
        ("legal-hard-14", ["Worcester, MA", "Boston-Cambridge-Newton, MA-NH", "Providence-Warwick", "Hartford-West Hartford-East Hartford, CT", "Bridgeport-Stamford-Danbury, CT"], True),
        ("legal-easy-11", "No", True), ("legal-hard-23", "DC", True),
        ("biomedical-easy-9", -0.00800397, True), ("biomedical-easy-9", -0.0081, False), ("biomedical-easy-6", "Stage IA", True),
        ("wildfire-hard-7", ["Northwest", 2020], True), ("wildfire-hard-7", "Northwest, 2020", True), ("wildfire-hard-7", ["Northwest", 2021], False),
        ("wildfire-hard-18", [False, True], True), ("wildfire-hard-18", [True, True], False),
        ("wildfire-hard-16", [6.326, 0.787], True), ("wildfire-hard-5", -1039, True), ("wildfire-hard-5", 1039, False),
    ]
    bad = [(i, a, e) for i, a, e in t if match(a, S[i]) != e]
    assert not bad, bad
    print(f"self-test passed: {len(data['questions'])} golds + {len(t)} variant cases")
