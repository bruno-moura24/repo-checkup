# repo-checkup

[![Testes](https://github.com/bruno-moura24/repo-checkup/actions/workflows/testes.yml/badge.svg)](https://github.com/bruno-moura24/repo-checkup/actions/workflows/testes.yml)

[Português](README.pt-BR.md)

Finds out that one of your projects stopped working before the people who visit your GitHub do.

Every week, it installs each of your public Python repositories on a clean machine, imports the libraries and runs the tests. If something breaks, it opens an issue. When the project works again, it closes the issue.

One workflow file in one repository covers all your projects. You don't need a fork, a GitHub App or a personal access token.

## Why it exists

A project nobody touches also breaks: libraries change, and whoever clones it months later gets an error. The author doesn't notice, because the old versions are still installed on their machine.

On the first run with my own repositories, one of them installed with no errors and failed to open:

```text
ImportError: cannot import name 'HfFolder' from 'huggingface_hub'
```

The project pinned the version of Gradio but not of `huggingface_hub`, which came along with it and had removed that function. `pip install` doesn't report this, so there is a separate step that only imports the libraries.

## How to use it

1. Choose a repository that you update often, such as your profile one. GitHub turns off scheduled runs in public repositories after 60 days without activity. Issues must be enabled in it.
2. In that repository, create `.github/workflows/checkup.yml` with the content below.
3. In **Actions → Checkup**, click **Run workflow** to see the first result without waiting for Monday.

```yaml
name: Checkup

on:
  schedule:
    - cron: "17 9 * * 1" # Mondays, 9:17 UTC
  workflow_dispatch:

permissions: {}

concurrency: checkup

jobs:
  discover:
    runs-on: ubuntu-latest
    outputs:
      projects: ${{ steps.discover.outputs.projects }}
    steps:
      - id: discover
        uses: bruno-moura24/repo-checkup@v2
        with:
          step: discover

  # Runs the code of each project, so it gets no permissions and no cache.
  test:
    needs: discover
    if: needs.discover.outputs.projects != '[]'
    runs-on: ubuntu-latest
    timeout-minutes: 120
    permissions: {}
    cache-mode: none
    strategy:
      fail-fast: false
      max-parallel: 4
      matrix:
        project: ${{ fromJSON(needs.discover.outputs.projects) }}
    name: test ${{ matrix.project.name }}
    steps:
      - uses: bruno-moura24/repo-checkup@v2
        with:
          step: test
          project: ${{ toJSON(matrix.project) }}

  report:
    needs: [discover, test]
    if: ${{ !cancelled() && needs.discover.result == 'success' && needs.discover.outputs.projects != '[]' }}
    runs-on: ubuntu-latest
    permissions:
      issues: write # opens and closes the issues in this repository
    steps:
      - uses: bruno-moura24/repo-checkup@v2
        with:
          step: report
          projects: ${{ needs.discover.outputs.projects }}
```

Each broken project gets one issue in that repository. The run summary shows one line per project.

### Options

The `discover` step accepts a `config` in TOML:

```yaml
        with:
          step: discover
          config: |
            python = "3.12"            # default version, 3.10 or newer
            ignore = ["needs-database"]

            [repos.my-audio-project]
            python = "3.11"
            system = ["libportaudio2"]  # Ubuntu packages
```

For messages and issues in Portuguese, add `language: pt-BR` to the three steps.

## How it works

```mermaid
flowchart LR
    A["Discover<br/>lists the repositories"] --> B["Test<br/>one clean machine per project"]
    B --> C["Report<br/>opens, updates or closes the issue"]
```

1. **Discover:** uses the GitHub API to choose the public Python repositories that have a `requirements.txt`. Forks and archived repositories are left out.
2. **Test:** downloads, installs, imports each declared dependency and runs `pytest` if there are tests. On failure, it repeats everything once.
3. **Report:** compares the result with the open issue and decides what to do.

| Result | No open issue | Open issue |
|---|---|---|
| Works | nothing | closes it and comments |
| Fails with the same error | opens one | nothing |
| Fails with another error | opens one | updates it and comments |
| Could not tell | nothing, and the run fails | nothing, and the run fails |

## Security

Installing a package runs other people's code. That is why each step runs in its own job:

| Job | Runs project code? | Permissions |
|---|---|---|
| discover | no | none |
| test | **yes** | none, and no cache access |
| report | no | `issues: write` in this repository only |

- **The test result is not trusted.** It comes from the machine that ran the project, so its format and size are checked, and it never chooses where to write.
- **Writes are not repeated.** If the API fails while creating an issue, the issue may exist anyway. The next run checks before opening another.
- **Keep the three jobs separate.** Putting everything in one job would give the tested code access to your issues.
- To be sure that the code you run never changes, replace `@v2` with the full commit SHA of a release.

## Limits

- Only Python projects with a `requirements.txt` at the root, in repositories that are public.
- In projects without tests, it confirms that the libraries install and open, not that the program works.
- A test that needs a database or another service fails. Add that project to `ignore`.
- If a Linux package is missing, the error looks like the project's. Add the package to `system`.
- If you ignore, rename or delete a project that has an open issue, close that issue yourself.
- It needs GitHub's Ubuntu machines (`ubuntu-latest`).

## One issue in each project

The version that runs on my own repositories opens the issue inside the broken project. That needs a GitHub App, because the automatic token only reaches one repository. To use it this way, fork this repository, edit [`checkup.toml`](checkup.toml) and follow [the GitHub App guide](docs/github-app.md) (in Portuguese).

## On your computer

```bash
pip install -r requirements-dev.txt
python -m pytest

python -m checkup --idioma en descobrir --dono your-user > projects.json
python -m checkup --idioma en testar your-user/your-project
python -m checkup --idioma en avisar --repos projects.json --simular
```

`testar` runs the project's code on your machine. Use it only with projects that you trust. `--simular` only shows what would happen.

## Contributing

Questions, ideas and fixes are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). To report a security problem, follow [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
