- id: C1
  severity: blocking
  where: 点検の決まり「同じプロセスかの照合」(2) と「登録する内容」
  finding: 照合では「run-notify のスクリプトの絶対パス」が引数の表示に含まれるかを見ますが、登録する内容にスクリプトのパスが入っていません。このため実装者は、点検する側の `os.path.abspath(__file__)` と比べることになります。状態フォルダは本人に1つだけで、どのコピーの run-notify からも共有されます。別の worktree のコピーや、シンボリックリンクを通ったパス、`~/AI/...` 以外の経路で起動した実行は、点検する側のパスと一致しません。生きているのにラッパーも監視プロセスも「同じプロセスではない」と判定され、閉じられてしまいます。その場合、偽の `completion.json` が書かれ、通知が二重に届き、Orca のタスクは failed になった後で completed に変わります。既存の試験は常に同じ `SCRIPT` を使うので、AC3 の試験ではこの誤りを見つけられません。
  evidence: spec 76行「登録する内容: …実行の記録の場所、…ラッパーと監視プロセスの番号と、それぞれの起動時刻」（スクリプトのパスがない）。spec 74行「状態フォルダ … `${XDG_STATE_HOME:-~/.local/state}/run-notify`」（全コピーで共有）。scripts/run-notify:392 `child = [sys.executable, os.path.abspath(__file__), '--dir', str(run_dir), ...]`。tests/test_run_notify.py:11 `SCRIPT = Path(__file__).resolve()...`
  suggestion: 子プロセスに渡したスクリプトのパスの文字列そのものを登録し、点検ではその値と比べる。AC3 には「別のパス（コピーかシンボリックリンク）の run-notify から起動した、生きている実行を閉じない」試験を加える。

- id: C2
  severity: should
  where: 「項目の識別」の「解決済みの記録の場所（絶対パス）」と、照合の「`--dir <記録の場所>`」
  finding: 「記録の場所」が、解決した絶対パスなのか、子プロセスに渡した文字列なのかが決まっていません。子プロセスに渡す `--dir` は解決していない `str(run_dir)` です。macOS の既定の場所 `tempfile.gettempdir()` は `/var/folders/...` で、resolve すると `/private/var/...` になります。`--dir run` のような相対パスも、そのまま引数の表示に出ます。解決したパスで照合すると、生きている実行を閉じてしまいます（安全でない側に失敗する）。また単純な部分一致だと、`--dir /x/run` が `--dir /x/run2` にも一致します。
  evidence: scripts/run-notify:383 `run_dir = args.dir or Path(tempfile.gettempdir()) / 'agent-runs' / run_id`、:392 `'--dir', str(run_dir)`、:384 `RUN_NOTIFY_CHILD … == run_dir.as_posix()`
  suggestion: 次のどちらかに決める。(a) 親プロセスが解決した絶対パスを子プロセスと `RUN_NOTIFY_CHILD` に渡し、照合もその値で行う。(b) 子プロセスに渡した文字列を項目に別に登録して照合に使い、ハッシュだけを解決済みのパスから作る。照合は引数の区切りまで一致させる。

- id: C3
  severity: should
  where: 照合の「`LC_ALL=C ps -ww -o lstart=,command= -p`」
  finding: `lstart` は TZ 環境変数に従った現地時刻で表示されます。登録する起動者と点検する起動者で TZ が違うと（エージェントの実行環境による）、同じプロセスでも起動時刻が一致せず、生きている実行が閉じられます。
  evidence: spec 77行は `LC_ALL=C` だけを指定し、TZ を決めていない
  suggestion: `TZ=UTC LC_ALL=C ps …` に固定し、登録と点検の両方で同じ呼び出しを使うと明記する。

- id: C4
  severity: should
  where: 「取り合い」と「項目の識別」の「同じ記録の場所を指す古い項目は消す」
  finding: ロックを取るのは点検だけで、登録（同じ名前の項目への置き換え）やラッパーと監視プロセスによる自分の項目の削除がロックを取るかは決まっていません。書き手がロックを取らなければ、「ロックを持ったまま内容を確かめてから消す」だけでは、確かめた後で消すまでの間に置き換わった新しい項目を消してしまうおそれがあり、防げません。ロックをかける対象（項目のファイル自体か、別のロック用ファイルか）も決まっていません。さらに、記録の場所が使い回された直後で、新しいラッパーがまだ `running.json` を書いていない間は、古い項目について「両方消えた・完了記録なし・`running.json` なし」が成り立ちます。このとき新しい実行の場所に `completion.json` を書いてしまいます。
  evidence: spec 80行「`running.json` があり、その `wrapper_pid` が項目と食い違うときは…」（`running.json` がまだない場合を扱っていない）。spec 82行「ロックは待たずに取り」。scripts/run-notify:323 では、`running.json` はラッパーが起動した後に書かれる
  suggestion: 項目ごとのロック用ファイルを決め、登録・自分の項目の削除・点検のすべてがそのロックを取る（待たずに取るのは点検だけ）。`running.json` がないときは、記録の場所の作成時刻が項目の登録時刻より新しければ使い回しとみなす。あるいは、親プロセスが子プロセスを起動する前に `running.json` の雛形を書く。

- id: C5
  severity: should
  where: AC4・AC6 の「確かめ方」
  finding: 新しい仕様では、試験で起動するすべての run-notify が点検プロセスを切り離して起動します。ところが、残った点検プロセスを止める決まりは AC4 にしかありません。`TemporaryDirectory` を片付けている最中に点検プロセスが `active/`、ロック、ログに書き込むと、片付けが失敗し、試験が不安定になります。また、`ps` で `--sweep` を探して止める方法では、利用者が実際に動かしている点検まで止めてしまうおそれがあります。
  evidence: tests/test_run_notify.py:24-25, 97 など（ほとんどの試験が一時フォルダを使い、終わると片付ける）。spec 92行「試験の終わりに、残った点検プロセスを止める」（AC4 だけ）
  suggestion: 点検プロセスが自分の番号を状態フォルダ内のファイルに書き、点検の終わりにログへ印を残す。試験の補助関数は、その試験の状態フォルダに記録された番号だけを待つか止めてから片付ける。これをすべての試験の決まりとして AC6 に書く。

- id: C6
  severity: note
  where: 「点検の時機」の `sweep.log` の世代交代
  finding: 標準エラーは起動する側が `sweep.log` に向けて開きます。点検プロセスが始めに `sweep.log.1` へ名前を変えると、その点検自身のログは `.1` の側に書かれます。この順序の結果が意図したものかどうか、読み取れません。
  evidence: spec 79行「標準エラーは `sweep.log` に向ける。`sweep.log` が1 MiBを超えていたら、点検の始めに `sweep.log.1` へ置き換えて」
  suggestion: 起動する側が開く前に世代交代すると決める。あるいは、点検プロセスが世代交代した後に標準エラーを開き直すと決める。

- id: C7
  severity: note
  where: 「登録する内容」の起動時刻
  finding: 登録のときに `ps` が失敗したり時間切れになったりして起動時刻が取れない場合の扱いが決まっていません。
  evidence: none
  suggestion: 起動時刻を null として登録し、点検では「確かめられない」とみなして閉じない。理由は `sweep.log` に記録する。

- id: C8
  severity: note
  where: 「閉じ方」の通知と、目的「Orca のタスクが『実行中』のまま残らない」
  finding: Orca がタスクの更新を拒否したとき（spec によれば、別のセッションから閉じる通常の場合）、タスクが閉じるかどうかは、通知を受けた起動者が何をすべきか分かるかにかかっています。本文に入るのは ID と失敗の内容だけで、取るべき操作が書かれていません。後から閉じたときの件名の区分（「異常終了」か）も決まっていません。また、記録の場所が消えた項目（macOS は一時フォルダを定期的に掃除する）は、一覧から消すだけです。`show.json` も一緒に消えるので、Orca のタスクは dispatched のまま残り、通知も届きません。
  evidence: spec 81行「通知の本文にタスクと Run の ID と失敗の内容を入れ」、spec 83行「記録の場所が消えた項目…一覧の項目だけを消す」
  suggestion: 本文に、そのまま実行できる `orca orchestration task-update --id <task> --run <run> --status failed …` を入れる。件名は「異常終了」に決める。範囲を広げてよければ、登録のときにタスクと Run の ID も項目に保存する。

- id: C9
  severity: note
  where: AC5「他人のファイルを読んだり消したりしない」
  finding: 点検は項目に書かれた記録の場所で `running.json` と `show.json` を読み、`completion.json` を書きます。ところが、記録の場所の所有者やリンクを確かめる決まりがありません。Linux では既定の場所が共有の `/tmp/agent-runs/` なので、消えた記録の場所を他人が作り直せます。
  evidence: scripts/run-notify:383 `Path(tempfile.gettempdir()) / 'agent-runs' / run_id`
  suggestion: 読み書きの前に、記録の場所を lstat で調べ、所有者が本人でシンボリックリンクでないことを確かめる。満たさない場合は一覧の項目だけを消す。

blocking: C1 の1件（生きている実行を、別のパスから起動された点検が閉じてしまう）。
