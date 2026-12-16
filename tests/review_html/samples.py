"""Build the two synthetic review examples. No service, viewer or real subscription."""

from contextlib import chdir
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from scripts.review_html.gemini import counts, too_long
from scripts.review_html.history import History, save
from scripts.review_html.render import prepare


SHORT = dict(
    title="予約した本の受け取り",
    conclusion="受取場所を予約時に選べるようにしました。駅前の窓口も選択肢に加えてよいですか？",
    changes=["受取場所を確認してから予約を確定できるようにしました。"],
    diagram=["本を選ぶ", "場所を選ぶ", "予約確定"],
    table=[["受取場所", "前回", "今回の案"], ["図書館", "選べる", "選べる"], ["駅前の窓口", "選べない", "選べる"]],
)
LONG = dict(
    title="予約した本の取り置き期限",
    conclusion="期限の前日にお知らせを送る設定を追加しました。送信時刻は朝9時でよいですか？",
    changes=["お知らせを送る日を、期限の当日から前日に移しました。",
             "受け取り済みの人と予約を取り消した人を、送信先から外しました。"],
    diagram=["前日の朝", "予約を確認", "対象に送信"],
    table=[["予約の状態", "前回", "今回の案"], ["取り置き中", "当日に送信", "前日に送信"],
           ["受取済み", "当日に送信", "送らない"], ["取り消し済み", "当日に送信", "送らない"]],
    sections=[dict(heading="送信前に確認すること", paragraphs=[
        "お知らせを送るのは、図書館で本を取り置いている人のうち、翌日に受け取りの期限を迎える人です。たとえば金曜日が期限なら、木曜日の朝にその時点の予約を確認します。水曜日のうちに受け取った人や、木曜日の開館前に予約を取り消した人には送りません。",
        "受け取る人が窓口を変更した場合は、予約の一覧にある新しい受取場所を使います。図書館と駅前の窓口では閉まる時刻が違うため、お知らせには窓口の名前と、そこで本を受け取れる最終時刻を一緒に載せます。予約した時点の場所が手元の控えに残っていても、変更後の場所を確認できます。",
        "取り置きの期限が延びた場合は、新しい期限に合わせて送る日を決めます。たとえば金曜日から日曜日に延びた場合、木曜日の朝に送る予定だったお知らせは対象から外れ、土曜日の朝に届きます。延長が決まる前に送ったお知らせは取り消せないため、予約の一覧で現在の期限を確認できるようにします。",
        "朝9時に送る案では、駅前の窓口に向かう前に場所を確認できます。午前中に本を受け取る人が多い場合は、開館時刻に合わせて送る案もあります。時刻を変えても、送信先を決める条件は同じです。"
    ])],
)


def git(*args):
    return subprocess.check_output(["git", "-c", "user.name=Example", "-c",
                                    "user.email=example@example.invalid", *args]).decode().strip()


def build(out, label, data, before, after):
    with TemporaryDirectory() as tmp, chdir(tmp), patch.dict(
            os.environ, HOME=tmp, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1"):
        git("init", "-q", "-b", "main")
        Path(".gitignore").write_text("/specs/*/reports/\n")
        for n, text in enumerate((before, after)):
            Path("予約の設定.txt").write_text(text)
            git("add", ".")
            git("commit", "-qm", f"example {n}")
        with History("library").locked() as history:
            comparison = history.compare("implementation", git("rev-parse", "HEAD^"))
            report = prepare(dict(kind="implementation", **data), comparison)
        source = report.documents["report.html"]
        assert too_long(source) == (label == "long")
        assert ("Gemini による確認は未実施" in source) == (label == "long")
        save(out / (label + ".html"), source)
        print(label, "sections", json.dumps(counts(source)))


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    out.mkdir(mode=0o700, parents=True, exist_ok=True)
    build(out, "short", SHORT, "本を選ぶ → 予約確定\n受取場所　図書館\n",
          "本を選ぶ → 場所を選ぶ → 予約確定\n受取場所　図書館、駅前の窓口\n")
    build(out, "long", LONG, "お知らせ　期限の当日\n対象　すべての予約\n",
          "お知らせ　期限の前日 朝9時\n対象　取り置き中の予約\n受取済み、取り消し済みを除く\n"
          "送信前の確認　現在の期限、受取場所、受取場所の最終時刻\n")
