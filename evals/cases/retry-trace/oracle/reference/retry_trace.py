def analyze(rows):
    jobs = ("build", "test")
    versions = {}
    for _, run, job, attempt, version, *_ in rows:
        if run == "R7" and job in jobs:
            key = job, attempt
            versions[key] = max(version, versions.get(key, 0))

    result = {"excluded": [], "superseded": [], "duplicates": [], "needed": {}}
    attempts = {}
    for line, run, job, attempt, version, time, code, _ in rows:
        key = job, attempt
        if run != "R7" or job not in jobs:
            result["excluded"].append(line)
        elif version < versions[key]:
            result["superseded"].append(line)
        else:
            evidence = attempts.setdefault(key, {})
            if (time, code) in evidence:
                result["duplicates"].append(line)
            else:
                evidence[time, code] = line

    # 最大版の先頭行の到着順を保ち、同時刻の失敗を区別する。
    first = None
    for (job, attempt), evidence in attempts.items():
        if len(evidence) == 1:
            ((time, code), line), = evidence.items()
            if code and (first is None or time < first[2]):
                first = job, attempt, time, code, line
    result["first_failure"] = first

    for job in jobs:
        last = max((n for name, n in attempts if name == job), default=None)
        evidence = attempts.get((job, last), {})
        if len(evidence) != 1:
            status = "未確認"
            result["needed"][job] = last
        else:
            _, code = next(iter(evidence))
            status = "失敗" if code else "成功"
        result[job] = status, last, list(evidence.values())

    if any(result[job][0] == "失敗" for job in jobs):
        result["decision"] = "不合格"
    else:
        result["decision"] = "保留" if result["needed"] else "合格"
    return result
