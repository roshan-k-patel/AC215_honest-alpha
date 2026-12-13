# The console

The console at `/console.html` is one keyboard-driven screen over the run data and the benchmark figures. It is a second way to read what the workspace shows. This page lists its views, its keys and its commands.

## What it reads and what it changes

The console reads these HTTP routes: the benchmark figures (`/benchmark`), the runs and their stage files, tests and transcripts (`/runs/...`), the datasets and their test history (`/datasets/...`), the ledger (`/log`) and the search (`/ask`, `/ask/index`).

It changes one thing. Its upload form sends a dataset with `POST /datasets`, as described in [Prepare your data](data.html). The form takes a CSV or a zip. It sends no operator token, so on a server with `WRITE_ACCESS_TOKEN` set, upload from the workspace.

The console cannot start an investigation or request the held-back check. Use the workspace for both.

The first time you open the console in a browser tab, an entry screen appears. Press Enter or Esc to continue as a guest. There is no sign-in. Add `?gate=none` to the address to skip the screen.

## The menu

The menu has seven items. Press the digit to jump to one.

| Key | View | Shows |
|---|---|---|
| `1` | Home | Where to start |
| `2` | Benchmark | How each approach and each model did on the benchmark datasets |
| `3` | Runs | Benchmark runs, by suite run or one by one, the settings sweep, and the runs on your own data |
| `4` | Your data | The datasets you uploaded, the count of tests on each and the bar it now faces. The upload form is here. |
| `5` | Test counts | Every counted test, with the bar after each one |
| `6` | Search transcripts | A question about past runs, answered with passages from their transcripts |
| `7` | Help | Keys, commands and what the words mean |

A run opens on four tabs: **Overview**, **Steps**, **Transcript** and **Files**. Each view has an address in the URL hash, such as `#/runs` or `#/run/<run_id>`, so Back, Forward and shared links work.

## Keys

| Key | Action |
|---|---|
| `↑` `↓`, or `k` `j` | Move the cursor from line to line |
| `←` `→` | Move along a row of controls. `←` at the start of a line goes to the menu. |
| `Enter` | Open or press what the cursor is on |
| `Esc` or `Backspace` | Go back one level |
| `PageUp` `PageDown` | Move ten lines |
| `Home` `End` | First and last line |
| `1` to `7` | Jump to a menu item |
| `/` | Go to the command line |
| `?` | Open Help |

While you type in a field, other keys go to the field. In a field on the screen, `↑` and `↓` leave it. In the command line, `Esc` returns to the screen.

## Commands

Press `/`, type a command and press Enter.

| Command | Action |
|---|---|
| `home`, `benchmark`, `runs`, `data`, `counts`, `help` | Go to that view |
| `suites`, `cases`, `sweep`, `yours` | Open Runs on suite runs, single runs, the settings sweep, or your runs |
| `upload` | Open the upload form |
| `open r-...` | Open a run by its id. Pasting a run id alone also works. |
| `search` followed by a question | Search the transcripts |
| `filter` followed by words | Filter the list on the screen |
| `results` | Open `/results.html` in a new tab |
| `looks`, or `look` followed by a name | Choose the colour and type set |
| `back` | Go back one level |

The Help view in the console lists the same keys and commands, with a glossary of the words the console uses.

## Next

- [Read the results](results.html)
- [Search the log](search.html)
- [Benchmark results](benchmark-results.html)
