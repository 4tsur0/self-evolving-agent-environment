- id: C1
  severity: should
  where: spec「点検の決まり」の「登録する内容」(spec.html:75)、AC1 (spec.html:87)
  finding: 一覧の項目を何で識別するのか、登録する「run_id」がどの値なのかが決まっていない。`--dir` を指定すると、外側のプロセスとラッパーで run_id が食い違う。外側は毎回新しい時刻と乱数の値を作り、ラッパーは `--dir` のフォルダ名を使う。そのため、ラッパーが正常に終わったときに自分の項目を見つけられず、AC1 の「正常に閉じると一覧から消える」を満たせないおそれがある。また、フォルダ名で識別すると、`.../a/run` と `.../b/run` のように同じ名前のフォルダを使う別々の実行が衝突する。
  evidence: scripts/run-notify:381-382（`run_id = args.dir.name if args.dir and os.environ.get('RUN_NOTIFY_CHILD') else None` → 外側では新しく生成）、scripts/run-notify:406（ラッパーの記録は `'run_id': run_id`）、既存の試験はすべて `--dir` を使う（tests/test_run_notify.py:33,108 など）
  suggestion: 項目の識別子を仕様で決める。たとえば外側が作った識別子を、環境変数か内部用の引数でラッパーと監視プロセスに渡す。または、解決済みの run_dir の絶対パスから作ったハッシュを使う。登録する run_id は外側の値かラッパーの値かを明記し、AC1 では `--dir` を指定した場合も試す。

- id: C2
  severity: should
  where: 「閉じる条件」(spec.html:78)、「片付け」(spec.html:81)、AC3/AC5
  finding: 同じ記録の場所が新しい実行に使い回された場合が考慮されていない。古い実行が異常終了して項目が残り、その記録フォルダを消してから同じ `--dir` で新しく起動すると、新しい実行には `completion.json` がまだない。古い項目のラッパーと監視プロセスは消えているので閉じる条件に当てはまり、動いている新しい実行が閉じられる。`--show` の実行なら、新しい実行の `show.json` を読んで、そのタスクを `failed` にしてしまう。今の監視プロセスにはこの場合を防ぐ確認があるのに、仕様にはない。
  evidence: scripts/run-notify:294-297（`if record['wrapper_pid'] != args.monitor: return  # The caller has reused --dir for a new run.`）。外側は既存のフォルダでは失敗する（scripts/run-notify:388 の `exist_ok=detached_child`）ため、起きるのは一度消して作り直した場合に限られる。
  suggestion: 閉じる条件に次を加える。記録の場所に `running.json` があり、その `wrapper_pid`（または C1 の識別子）が項目と食い違うときは、別の実行とみなし、`completion.json` と Orca には触れず項目だけを消す。登録するときに、同じ run_dir を指す古い項目を消してもよい。AC3 に「使い回された記録の場所」の試験を加える。

- id: C3
  severity: should
  where: 「点検する起動」(spec.html:76)
  finding: 「`RUN_NOTIFY_CHILD` の付いたラッパー」は、環境変数があるかどうかだけで判定するとも読める。しかしこの変数は、ラッパーが起動する利用者のコマンドにも引き継がれる。存在だけで判定すると、`run-notify --detach` の中で動くエージェントや試験から起動された run-notify はすべて点検しなくなる。
  evidence: scripts/run-notify:396（`env={**os.environ, 'RUN_NOTIFY_CHILD': run_dir.as_posix()}`）、scripts/run-notify:326（コマンドの Popen に env を渡さないので変数を引き継ぐ）、scripts/run-notify:384（ラッパーは `os.environ.get('RUN_NOTIFY_CHILD') == run_dir.as_posix()` で見分けている）。tests/test_run_notify.py:15-17 もこの変数を取り除いていない。
  suggestion: 内部の起動は「`--view`・`--monitor`・`detached_child`（`RUN_NOTIFY_CHILD` が自分の run_dir と一致する）」と明記する。切り離した実行の中から起動した run-notify も点検する、という試験を加える。

- id: C4
  severity: should
  where: 目的 (spec.html:49)、「閉じ方」(spec.html:79)、AC4 (spec.html:90)
  finding: 目的は「Orca のタスクが『実行中』のまま残らない」ことだが、仕様は拒否される場合を「エラーを記録する」だけで済ませている。点検は新しい起動者の環境（`ORCA_TERMINAL_HANDLE` やセッション）を引き継いで Orca を呼ぶのに対し、今の `close_task` は元の起動者の環境を引き継いだラッパーや監視プロセスから呼ばれている。別のセッションからの `task-update` を Orca が受け付けるかどうかは確かめられておらず、仕様もどの環境で呼ぶかを決めていない。拒否されるのが普通なら、目的の半分は設計の段階で満たせない。さらに、元の起動者への通知の本文は「完了記録を確認してください」だけなので、受け取った起動者はタスクを自分で閉じればよいとは分からない。
  evidence: scripts/run-notify:396（ラッパーと監視プロセスは元の起動者の環境を引き継ぐ）、scripts/run-notify:166-167（`task-update --id … --run …`）、scripts/run-notify:96-97（通知の本文）。Orca が別のセッションからの更新を受け付けるかは未検証。
  suggestion: (1) 点検は自分の環境で Orca を呼ぶ。元の `ORCA_*` を名乗る操作は「奪う操作」として禁止するのかを明記する。(2) 実際の Orca で、別のセッションからの `task-update` が通るかを一度確かめ、根拠として残す。(3) 閉じられなかったときは、通知の本文に task と run の ID と失敗の内容を入れ、元の起動者が閉じられるようにする。AC4 で本文を確認する。

- id: C5
  severity: should
  where: 「点検の時機」(spec.html:77)、AC4 (spec.html:90)
  finding: 切り離した点検プロセスの標準入出力をどこへつなぐかが決まっていない。呼び出し元の標準出力や標準エラーのパイプを引き継ぐと、`subprocess.run(capture_output=True)` は出力が閉じるまで戻らない。Orca が応答しないと最長 90 秒以上待たされ、AC4 の「終了も遅れない」を満たせず、既存の試験も時間切れ（60 秒）になる。点検自身のエラーをどこに残すかも決まっていない。
  evidence: tests/test_run_notify.py:19（`capture_output=True … timeout=60`）、scripts/run-notify:395-397（今の `--detach` は runner.log に向け、`start_new_session=True` で切り離している）、scripts/run-notify:99,108（時間の上限は 60 秒と 30 秒）
  suggestion: 点検プロセスは `start_new_session=True` で起動し、標準入力と標準出力を DEVNULL に、標準エラーを状態フォルダ内の 600 のログか DEVNULL に向けると明記する。

- id: C6
  severity: note
  where: AC4 (spec.html:90)
  finding: 「すぐ起動し、終了も遅れない」には数値の基準がなく、合否を判定しにくい。また、前景で動く新しい実行は、自分の通知を同期で送る（上限 60 秒）。偽の orca を一律に応答しなくすると、点検とは関係なく遅れて試験が失敗する。
  evidence: scripts/run-notify:99、spec.html:90
  suggestion: 「偽の orca が点検の呼び出しで 60 秒止まっても、起動したプロセスは 2 秒以内に戻る」のような上限を決める。新しい実行は `--no-notify` にするか、点検の呼び出しだけを止める形で試す。

- id: C7
  severity: note
  where: 「取り合い」(spec.html:80)、「片付け」(spec.html:81)
  finding: 「壊れた項目は消す」という決まりが、別のプロセスがまさに書き込んでいる登録の仮ファイルにも当てはまりうる。そうなると登録が消え、その実行は二度と点検されない。仕様が守っているのは、途中で止まった点検の残骸だけである。ロックを待つかどうかも決まっていない。待つ形にすると、Orca が応答しないときに点検プロセスが待ち行列になって溜まる。
  evidence: spec.html:80-81
  suggestion: 決まった拡張子のファイルだけを項目とみなす。仮ファイルは無視するか、一定時間たったものだけを消す。ロックは `LOCK_NB` で取り、取れなければその項目を飛ばす。

- id: C8
  severity: note
  where: 「登録する内容」(spec.html:75)、制約の「提案」(spec.html:101)
  finding: 同じプロセスかを照合するため、利用者のコマンドの引数全体（プロンプトを含みうる）を `~/.local/state` に保存することになる。この場所は一時フォルダの記録より長く残る。また、登録時に Python 側の argv をつないだ値と、点検時の `ps` の出力を比べると、改行などの表記の違いで一致しない。その結果、生きている実行を「番号が再利用された」と判定するおそれがある。
  evidence: spec.html:75,101
  suggestion: 登録時と点検時に同じ方法（同じ `ps` の呼び出し）で値を取り、引数そのものではなくハッシュを保存する。

- id: C9
  severity: note
  where: AC6 (spec.html:92)
  finding: 変更前のコードには一覧がないので、再現試験は監視プロセスの番号を自分で探す必要がある（例: `ps` で `--monitor <wrapper_pid>` を探す）。さらに、先にラッパーを止めると監視プロセスが正常に閉じてしまい、変更前のコードでも試験が通ってしまう。
  evidence: scripts/run-notify:286-302、tests/test_run_notify.py:31（間隔 0.05 秒）
  suggestion: 確かめ方に「監視プロセスを先に強制終了する」「番号は一覧に頼らずに見つける」と書き加える。

blocking: none
