def analyze(rows):
    """各行は (行ID, run, ジョブ, 試行, 版, 終了時刻, 終了値, メモ)。"""
    return {
        "excluded": [], "superseded": [], "duplicates": [],
        "first_failure": None,
        "build": ("未確認", None, []),
        "test": ("未確認", None, []),
        "decision": "保留",
        "needed": {"build": None, "test": None},
    }
