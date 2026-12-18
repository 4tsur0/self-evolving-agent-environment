- id: C1
  severity: should
  where: 「目的」第2段落／AC2「観察できる結果」
  finding: 目的は「Orca のタスクが『実行中』のまま残らないようにする」と書いています。しかし、仕様自身の結論では、別のセッションからの `task-update` は拒否されると確認済みです。発端の事例は、Orca の再起動後に別の起動者が点検する状況です。この場合、点検はタスクを閉じられません。タスクは元の起動者が通知を読んでコマンドを実行するまで `dispatched` のまま残ります。元の起動者がもういなければ、ずっと残ります。AC2 の「Orca のタスクが `failed` になり」は、更新を受け付ける模擬 Orca でしか成り立たない代わりの指標です。目的が実際の環境で満たされたかを確かめていません。
  evidence: 結論「別のセッションからはタスクの更新が拒否されるため（2026-12-18 に確認）」。目的「実行の記録と Orca のタスクが「実行中」のまま残らないようにする」。危険「元の起動者がもう存在せず、通知が届かない場合がある」
  suggestion: 目的を「記録は必ず閉じる。Orca のタスクは、更新が受け付けられれば閉じる。拒否されたら元の起動者に閉じ方を届け、届かなければその旨を記録する」に絞ってください。AC2 の観察結果には「Orca が更新を受け付ける場合」という条件を付けてください。「拒否されて通知も届かなければ、タスクは残る」ことを危険の節に書いてください。

- id: C2
  severity: should
  where: 「閉じる条件」(2)〜(4)、AC3「記録の場所が新しい実行に使い回されていれば、新しい実行を閉じない」
  finding: 世代の印の照合 (2) と排他ロック (3) は、点検が開いたファイルに対して行います。そのファイルが今の記録の場所にある `live.lock` と同じものかは、どこでも確かめ直しません。次の順で起きると、新しい生きている実行が閉じられ、`completion.json` が書き込まれます。(a) 点検が古い `live.lock` を開く。(b) 利用者が記録の場所を消し、同じパスで新しい実行を始める（起動元は既にあるフォルダには `mkdir(exist_ok=False)` で失敗するので、使い回しは消して作り直す形になる）。(c) 点検が、消された古いファイルの排他ロックを取る。印は古いものなので一致する。(d) 点検がパスで `completion.json` がないことを確かめ、新しいフォルダに排他的に作る。(4) はパスで見直しますが、ロックしたファイルがまだそのパスにあるかは見ていません。
  evidence: scripts/run-notify:388 `run_dir.mkdir(parents=True, mode=0o700, exist_ok=detached_child)`。仕様「(4) ロックを持ったまま completion.json がないことを確かめ直す」
  suggestion: (3) の後、ロックを持ったまま `fstat(fd)` と `lstat(<記録の場所>/live.lock)` の `st_dev`/`st_ino` が一致することを確かめてください。世代の印もそのファイルから読み直してください。一致しなければ閉じません。AC3 の試験には「点検がファイルを開いた後に記録の場所が作り直される」場合を加えてください（試験用の待ちを差し込む、など）。

- id: C3
  severity: should
  where: 「閉じ方」
  finding: 後から閉じるときに `running.json` を消すかが書かれていません。今の `finish()` は `completion.json` を書いた後に `running.json` を消します。既存の試験もそれを前提にしています。仕様は「今の監視プロセスの記録と同じ項目に」と記録の内容だけを指定し、`finish()` は「順序と本文は変えない」としています。これだと、後から閉じる経路を別に作る実装者が `running.json` を残すことがあり得ます。その場合、`running.json` で「実行中」と判断する利用側（EVA監視盤など）では、実行中のまま残ります。
  evidence: scripts/run-notify:255 `(run_dir / 'running.json').unlink(missing_ok=True)`。tests/test_run_notify.py:65 `self.assertFalse((d / 'running.json').exists())`
  suggestion: 閉じ方に「`completion.json` を作った後に `running.json` を消す（`finish()` と同じ）」と加え、AC2 の確認項目にも入れてください。

- id: C4
  severity: should
  where: AC5「一覧の外のファイル、リンクの先、他人のファイルや記録の場所を読んだり書いたり消したりしない」
  finding: 字面どおりに読むと、閉じる処理そのものが禁じられます。閉じる処理では、一覧の外にある記録の場所の `live.lock`・`running.json`・`show.json` を読みます。`completion.json` と仮ファイルを書き、C3 のとおりなら `running.json` も消します。この AC を試験に起こすとき、何を「触ってはいけないファイル」とするかが決まりません。
  evidence: 「閉じ方」「`completion.json` は…排他的な作成で書く」。AC5 本文
  suggestion: 禁止の範囲を「片付けの場合」と「本人の所有でない記録の場所やリンク」に限ってください。閉じるときに読み書きしてよい記録の場所のファイルを列挙してください（`live.lock`、`running.json`、`show.json`、`completion.json` と仮ファイル）。

- id: C5
  severity: should
  where: 結論、「閉じ方」（通知の宛先）、AC4
  finding: 承認済みの方法は「元の起動者へ Orca 経由で通知する」です。しかし、点検する側の環境から `orca orchestration send --to <元の宛先>` が実際に届くかは確かめられていません。別のセッションから送る場合や、Orca 以外で起動されて `ORCA_*` がない環境から送る場合がこれに当たります。確認が書かれているのは `task-update` の拒否だけです。試験はすべて偽の Orca を使うので、肝心の経路が働かなくても受入条件は通ります。
  evidence: 仕様の「2026-12-18 に確認」は `task-update` だけを指す。リポジトリには、別のセッションからの `send` を確かめた記録が見当たらない（`orchestration send` の grep では docs/10-DELIVERY-FLOW.md:141 の worker 宛てだけ）
  suggestion: 実際の環境での確認を1つ加えてください。別のセッションの端末から点検を起こし、元の起動者に handoff が届くこと、届かなければ `notify` に理由が残ることを確かめます。完了報告に、そのコマンドと終了値を残してください。

- id: C6
  severity: note
  where: AC3「番号が別のプロセスに再利用されていれば消えたものとして扱う」
  finding: 確かめ方の試験一覧に、番号の再利用の試験がありません。生存のロック方式では自然に成り立ちますが、このままでは確かめられません。
  evidence: AC3 の確かめ方の列挙に「再利用」がない
  suggestion: 項目の `wrapper_pid` を生きている無関係のプロセス（試験自身など）に書き換えても閉じられる、という試験を加えてください。または、この文を外してください。

- id: C7
  severity: note
  where: 「閉じ方」「`--show` の実行なら」
  finding: `--show` だったかどうかの判断のもとが決まっていません。登録する内容には `--show` もタスクの ID も入っていません。
  evidence: 「登録する内容」の列挙
  suggestion: 「記録の場所の `show.json` に `task` があれば `--show` の実行とみなす（`finish()` と同じ）」と明記してください。

- id: C8
  severity: note
  where: 「閉じ方」（元が `--no-notify` でタスクの更新にも失敗した場合）
  finding: 閉じるコマンドは `completion.json` にしか残らず、誰にも知らされません。タスクは残り続けます。仕様が承認済みの方針どおりかもしれませんが、どこにも書かれていません。
  evidence: 「元が `--no-notify` なら通知しない」
  suggestion: この場合も `sweep.log` に閉じるコマンドを残す、と書き添えてください。

- id: C9
  severity: note
  where: 「閉じ方」（通知の本文に入れる `task-update` のコマンド）
  finding: 本文の引数（`--result` の文や記録のパス）にはスペースや日本語が入ります。そのまま貼って実行できる形にするための引用方法が指定されていません。
  evidence: scripts/run-notify:166-167
  suggestion: `shlex.join` で組み立てることと、試験で本文のコマンドを `shlex.split` して元の引数に戻ることを確かめる、と明記してください。

- id: C10
  severity: note
  where: 「取り合い」（書き手は最大2秒待つ）と AC4（`--detach` の起動は2秒以内に戻る）
  finding: 登録で一覧のロックを2秒待つと、起動自体が2秒を超え得ます。2つの数値の関係が決まっていません。試験は競合のない状態でしか測らないので通りますが、決まりの上では食い違っています。
  evidence: 「それ以外の書き手は最大2秒待ち」。AC4「2秒以内に戻り」
  suggestion: 待ち時間を短くする（例えば0.5秒）か、AC4 の上限を「競合がないとき」と限ってください。

- id: C11
  severity: note
  where: 結論・「同じプロセスかの照合」の「2026-12-18 に確認」（3か所）
  finding: 確認したという事実に、出典（記録のパス、コマンドとその終了値）が付いていません。この3つは、どの手段で照合するかとタスクの閉じ方を決める根拠です。
  evidence: 「2026-12-18 にこの Mac で確認」「2026-12-18 に確認」
  suggestion: 確認の記録へのパスを添えてください（Project Wiki の lessons、または specs 配下の記録）。

- id: C12
  severity: note
  where: 範囲「編集してよいパス」`docs/02-MACRO.md`
  finding: 説明書の更新は編集してよい範囲に入っていますが、受入条件にありません。docs/02-MACRO.md:51 の今の説明（監視プロセスだけが後始末する）が古いまま残っても、完了とされ得ます。
  evidence: docs/02-MACRO.md:51「`--detach` では別セッションの監視プロセスが30秒ごと…に確認し」
  suggestion: AC に「02-MACRO の run-notify の説明に、後から閉じる点検、状態フォルダの場所、`RUN_NOTIFY_STATE_DIR` を書き加える」を加えてください。

blocking: none
