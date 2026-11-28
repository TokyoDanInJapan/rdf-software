# Contributing

Thank you for helping to improve this course.

## Exercise work

Do your exercises in your own fork of the repository, as module [F0](part1-fundamentals/F0-setup/README.md) explains.
Do not open pull requests with exercise or capstone work against this repository. We close them without review.

## Report a mistake

Open an issue for:

- a file that does not parse, or a check that gives the wrong result
- text that is wrong, unclear or out of date
- a broken link.

Give the module (for example `S7`), the file and the line. For a wrong result, copy the command that you ran and its
output into the issue.

## Suggest a change

For a small fix, such as a typo, a broken link or a one-line correction, open a pull request directly.

For a larger change, such as a new exercise or a change to the case study, open an issue first. The ParcelHub views
depend on each other, so a change in one view can break the exercises of later modules.

## Check your change

Before you open a pull request, run the same checks as CI, from the repository root:

```bash
python tools/check.py --course
python tools/selftest.py
python part2-software-design/parcelhub/scripts/verify_design.py part2-software-design/parcelhub/data/*.ttl
```

Every solution must pass its checks, and every exercise must still fail them. If you change an exercise or a check,
update the number of problems that the module's README gives. Write in British English, and keep standard terms such
as `rdfs:label` and `sh:minCount` in their standard spelling.

## Licence

By contributing, you agree that your contribution is available under the [MIT licence](LICENSE) of this repository.
