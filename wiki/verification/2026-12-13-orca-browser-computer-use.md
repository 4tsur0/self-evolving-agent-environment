---
title: Orcaの内蔵ブラウザーとComputer Useの起動確認
status: observed
checked_at: 2026-12-13
source: Orca worker からの tab create、computer capabilities、computer permissions のJSON応答
applies_to: 当日のローカルOrcaホスト（darwin）
---
# Orcaの操作確認

## 観測（JST）

`orca skills get orca-cli`、同 `--reference references/browser.md`、`orca skills get orca-computer-use`、`orca agent-context` で手順を確認した。

- 13:29:52 頃、`orca computer capabilities --json` は `unsupported_capability` を返した。原文は “computer-use has no native provider for darwin because Orca Computer Use.app was not found or this macOS version is unsupported. For local development, run pnpm build:computer-macos and restart Orca from this worktree.”
- 同時刻の `orca computer permissions --json` は `accessibility_error` で “Orca Computer Use.app was not found”。電卓の起動、ツリー取得、入力、結果確認、撮影、終了は未実施。
- 13:30:00 の `orca tab create --url https://example.com --json` と 13:30:03 の `orca tab create --url "file://$S/probe.html" --json` は両方とも `browser_unavailable` で “Browser automation is unavailable on this host.”。Sは一時領域。入力欄とコピーボタンのHTMLを用意したが、ページIDが得られず、タイトル・本文、入力、クリック、出力、撮影は未検証。閉じる対象のタブは取得できなかった。
- CLI上の承認要求や明示的な権限拒否は観測しなかった。アクセシビリティと画面収録の許可状態は不明。設定・依存関係は変更していない。

## 追加確認（Claude、同日）

- `orca status` は `appRunning: true`（常駐サービスのnodeプロセス）、`desktopWindowStatus: blocked`、`degraded: The installed Electron browser provider failed to start. (Installed Electron browser provider did not become ready: no runtime metadata)` を返した。内蔵ブラウザーはデスクトップアプリ側のElectronが動いていないと使えないと考えられる。
- `~/Applications/Orca.app`（1.4.308）を検索したが、`Orca Computer Use.app` は同梱されていなかった。

## 仮説

ネイティブアプリの欠落がComputer Useの失敗原因の候補。ブラウザーは、ログイン中の画面でOrcaのデスクトップアプリを起動していないこと（SSH経由の作業など）が原因の候補。デスクトップアプリを開いた状態で再確認する。OS互換性やブラウザー側の原因は切り分けていない。
