## コールドリードの結果（spec.html rev 5bce4702…）

```
- id: C1
  severity: blocking
  where: 「点検の決まり」の「登録する内容」と「閉じる条件」、「必須の制約と、提案にすぎない方法」の提案行
  finding: 同じプロセスかどうかの照合を「同じ ps の呼び出しで取った起動時刻と引数のハッシュ」で決めているが、この方法では、登録時と点検時に同じプロセスを見ても値が一致しない場合がある。一致しなければ「番号が再利用された」とみなされ、生きている実行を閉じてしまう。これは仕様が防ぎたい最大の危険と逆向きの失敗である。
    (a) macOS/BSD の ps は、-ww を付けないと command 列を端末の幅で切り詰める。幅は stdout/stderr/stdin のどれかが端末ならその幅、どれも端末でなければ 79 になる。登録する起動元の stdin は端末のことがあるが、点検プロセスは stdin/stdout が /dev/null で stderr がログである。そのため同じ呼び出しでも切り詰め方が変わる。run-notify の引数（python のパス、スクリプトのパス、--dir と一時フォルダのパス）は 79 文字を超える。
    (b) 登録できるのは Popen が戻った直後だけである。macOS の framework 版 Python（python.org 版や Homebrew 版）では、bin/python3 が Python.app 内の実行ファイルへ exec し直し、argv[0] を置き換えるため、登録時と点検時で command が変わりうる。
  evidence: scripts/run-notify:398-399（ラッパーと監視プロセスの PID が分かるのは各 Popen が戻った後）、:1（#!/usr/bin/env python3）。spec の提案は「LC_ALL=C ps -o lstart=,command= -p」で -ww がない。(a)(b) は手元で実行していないので未検証。次の比較で確かめられる: 端末から `ps -o command= -p <pid>` を実行した結果と、`ps -o command= -p <pid> </dev/null 2>/dev/null | cat` の結果。それから、実行中の run-notify の ps 表示を sys.executable と見比べる。
  suggestion: `ps -ww` を必須にする。照合は lstart を主にし、引数は全体のハッシュではなく、スクリプトの絶対パスと `--dir <run_dir>`（監視プロセスなら `--monitor <pid>` も）が含まれるかで確かめる。あるいは、ラッパーと監視プロセスが起動後に自分の照合値を記録する。AC3 には「登録と点検で stdin や端末の有無が違っても、生きている実行を閉じない」試験を加える。
- id: C2
  severity: should
  where: 「閉じる条件」と「取り合い」、AC3
  finding: 点検とラッパー・監視プロセスの間の競合について決まりがない。ロックは点検プロセスどうしにしか効かない。completion.json がないことを先に確かめてから生死を見る順序だと、その間に監視プロセス（またはラッパー）が completion.json を書いて終わる場合がある。すると点検側は「両方消えた」と判定して閉じ、completion.json の上書き、二重の通知、completed になったタスクの failed への書き換えが起こる。
  evidence: spec「閉じる条件: completion.json がなく、ラッパーと監視プロセスの両方が…」（確かめる順序は書かれていない）。今の監視プロセスは消えたのを見てから確かめ直している（scripts/run-notify:290-291「Recheck after its last possible write」）。
  suggestion: 「両方が消えたことを確かめてから completion.json の有無を確かめ直し、書くときも上書きしない（O_EXCL やリンクで作る）」と明記する。AC3 に、監視プロセスが閉じた直後に点検が走る試験を加える。
- id: C3
  severity: should
  where: 「閉じ方」、AC4
  finding: 「今の監視プロセスと同じ閉じ方」と「拒否されたら通知の本文に ID と失敗の内容を入れる」が両立しない。今の finish() は通知を送ってからタスクを更新し、通知の本文も固定である。また「拒否」の定義がなく、時間切れなど他の失敗のときに ID を本文に入れるかが決まらない。
  evidence: scripts/run-notify:256-265（notify の後に close_task）、:97（固定の本文）。spec「必須: 今の監視プロセスによる後始末の動きを変えない」。
  suggestion: 後から閉じる経路だけ「task-update を先に行い、何らかの失敗（拒否・時間切れ・エラー）があれば、タスクと Run の ID と失敗の内容を本文に入れて通知する」と定める。finish() の順序は変えない。
- id: C4
  severity: should
  where: 「登録する内容」（--detach の時点）、AC1「正常に閉じると一覧から消える」
  finding: 起動元が両方の PID を知って登録できるのは、2 つ目の Popen が戻った後である。すぐ終わるコマンドでは、ラッパーが項目を消そうとする時点ではまだ項目がなく、その後に書かれた項目が一覧に残る。AC1 の試験は不安定になり、本番でも古い項目がたまる。
  evidence: scripts/run-notify:398-400
  suggestion: 起動元は登録した後に completion.json の有無を確かめ、あれば項目を消す。あるいは AC1 を「次の点検までに消える」と定める。
- id: C5
  severity: note
  where: AC1、「必須: 今の監視プロセスによる後始末の動きを変えない」
  finding: 監視プロセスが閉じたときに一覧の項目を消すかどうかが決まっていない（消さなければ次の点検で片付く）。
  evidence: none
  suggestion: どちらにするかを明記する。
- id: C6
  severity: note
  where: 「一覧の場所」、「点検の時機」（ログ）
  finding: active/ が $RUN_NOTIFY_STATE_DIR の下にも付くのかが読み取れない。ログを状態フォルダの直下に置くのか active/ に置くのかも分からない。既にあるフォルダの権限が 700 でない、または所有者が別人だった場合に、直すのか止めるのかも決まっていない（AC5 は「他人のファイル」に触れている）。
  evidence: spec「$RUN_NOTIFY_STATE_DIR、なければ … の下の active/」
  suggestion: `<state>/active/*.json` と `<state>/sweep.log` を明記し、所有者か権限が違えば点検しないと定める。
- id: C7
  severity: note
  where: 「点検する起動」
  finding: 切り離した点検プロセスをどう起動するか（隠しオプションなど）と、それを内部の起動に数えることが書かれていない。今の main() は `--` とコマンドがないと終了する。引数の誤りで終わる起動（--show だけ指定した場合など）でも点検するのかも決まっていない。
  evidence: scripts/run-notify:358-380
  suggestion: たとえば「`--sweep` は内部の起動で、点検しない」と内部の起動の一覧に加える。
- id: C8
  severity: note
  where: AC2「completion.json に後から閉じたことと理由、コマンドが生きていたかが残る」
  finding: 記録の項目名が決まっていないので、試験で何を確かめるかが実装次第になる。command_alive が PID だけを見る（照合しない）のは今の監視プロセスと同じだが、そのことが明記されていない。
  evidence: scripts/run-notify:298-301
  suggestion: たとえば `swept_at` と、`abnormal` の文言、`command_alive` を指定する。
- id: C9
  severity: note
  where: 「片付け」と「閉じる条件」の「項目だけを消す」
  finding: 項目をパスで消すと、記録の場所が消されて同じ --dir が使い直された場合に、同じキーの新しい実行の項目まで消すおそれがある。
  evidence: none
  suggestion: ロックを取ったまま、読み込んだ内容（または inode）が今の項目と同じことを確かめてから消す。
- id: C10
  severity: note
  where: 「点検の時機」のログ、AC4 の時間の試験
  finding: 点検のログが際限なく大きくなる。AC4 の偽の Orca は 60 秒止まるので、試験の後に点検プロセスが残る。試験の後片付けが書かれていない。
  evidence: none
  suggestion: ログの大きさに上限を設け、試験の終わりに残った点検プロセスを止めると明記する。
```

blocking: 1（C1）

注: 照合者には見せない合意記録（agreement.md）を開いてしまいましたが、上の指摘は spec とリポジトリだけに基づいています。
