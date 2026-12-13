# Your first report in five minutes

[Русский](quickstart.ru.md) · **English** · [Home](../../README.en.md)

1. Extract the supplied ZIP or open a checkout containing the [v1 fixture](../../demo/v1/manifest.json). Open a terminal in the directory containing `README.md` and `demo`.
2. Check `python3 --version`. We tested Python 3.12 with its standard library. On Windows use `py -3.12` in place of `python3`. No pip installation is required.
3. Run the commands separately. Each prints one Markdown report. Both languages use the same manifest for commands and expected results.

<!-- examples -->
```sh
python3 -I demo/check.py 36628187db7b8ba524d17a33c88de54f559f62f2
```

[READY FOR HUMAN REVIEW](../../demo/reports/ready.md) · exit code `0`

```sh
python3 -I demo/check.py e3a76018d4df4e751d07af46d66fd0e9d243767a
```

[BLOCKED](../../demo/reports/blocked.md) · exit code `1`
<!-- /examples -->

In the first report compare the requested SHA with both “Tested SHA” lines. In the second report the same two checks passed for a different commit. Ask for tests and review against the new SHA. Exit code `1` is expected here. Invalid SHA syntax gives code `2` without a verdict.

To save a report, append `> my-report.md` to a command in Bash or PowerShell 7.4+. Verify the hashes before forwarding. The UTC timestamp changes on each run. Keep keys and company repositories out of this demo.

[Try the team example](team.en.md) · [Troubleshooting and limits](guide.en.md)
