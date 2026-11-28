# F0: Set up the tools and validate your first graph

This module installs the tools that the programme uses and checks that they work. At the end, you can validate a graph
from the command line, read what the checker reports, and get the same check on every pull request in your own fork.
Complete it before module F1. It takes about 30 minutes.

## Learning objectives

After this module, you can:

- Run `python tools/check.py` on a module and read its report.
- Tell a syntax error from a validation failure.
- Keep your exercise work on a branch in your own fork, and open a pull request for it.

## What you need

| Tool           | Purpose                                          | Notes                      |
| -------------- | ------------------------------------------------ | -------------------------- |
| Git            | Version control of the course and your exercises | Any recent version         |
| GitHub account | Holds your fork of the course                    | A free account is enough   |
| Python         | Runs rdflib, pySHACL and the course checker      | 3.12 or later              |
| A text editor  | Edits Turtle files                               | Any editor that saves text. [Mentor](https://github.com/faubulous/mentor-vscode) is optional |

Every tool is free and open source. Nothing needs a licence key.

## Step 1: Get the course

1. Open [the course repository](https://github.com/TokyoDanInJapan/rdf-software) on GitHub and select **Fork**. GitHub
   creates a copy of the course under your account.
2. Clone your fork and create a branch for your work:

   ```bash
   git clone https://github.com/<your-github-name>/rdf-software.git
   cd rdf-software
   git switch -c exercises/<your-name>
   ```

Keep all your exercise changes on this branch. The `main` branch then stays a clean copy of the course, and you can
compare your work with it at any time.

## Step 2: Install the tools

Create a Python virtual environment in the repository and install the dependencies:

```bash
python -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` installs two libraries:

- **[rdflib](https://rdflib.readthedocs.io/)** parses, queries and writes RDF.
- **[pySHACL](https://github.com/RDFLib/pySHACL)** validates a graph against SHACL shapes.

Syntax highlighting for Turtle helps, but it is optional. If you use VS Code, install the free
[Mentor](https://github.com/faubulous/mentor-vscode) extension (`faubulous.mentor`). It highlights and checks Turtle,
TriG and SPARQL as you type, and it can browse the classes and properties of a vocabulary. Mentor also runs SHACL
checks of its own, which are not the course's checks. The course does not depend on any editor feature, because
`tools/check.py` is the check that counts.

## Step 3: Validate your first graph

Open [`examples/F0_first_graph.ttl`](examples/F0_first_graph.ttl):

```turtle
@prefix ex:   <https://course.example/f0#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .

# A first graph, to check that the tools work.

ex:greeter a ex:Service ;
    rdfs:label "Greeter" ;
    ex:greeting "Hello, RDF" ;
    ex:replicas 1 ;
    ex:ownedBy ex:platformTeam .

ex:platformTeam a ex:Team ;
    rdfs:label "Platform team" .
```

The file says that a greeter service exists, with a label, a greeting, one replica and an owning team. Module F1
explains each line.

Check it from the repository root:

```bash
python tools/check.py F0 --target examples
```

The checker prints one line:

```text
PASS  F0-setup, examples
```

The checker works in two stages:

1. **Parse.** Every RDF file in the module must be valid Turtle. If a file is not, the checker gives the file and the
   line.
2. **Validate.** The checker compares the graph with the rules in [`checks/F0_shapes.ttl`](checks/F0_shapes.ttl). The
   rules are SHACL shapes, which module F7 explains. For example, one shape says that every service needs exactly one
   owner, and that the owner must be a team.

## Step 4: Read an error

Make these changes to `examples/F0_first_graph.ttl` one at a time. After each change, run the check again and read the
report. Undo the change before you make the next one.

1. Delete the full stop after `ex:ownedBy ex:platformTeam`.
2. Delete the line `@prefix rdfs: ...`.
3. Change `ex:replicas 1` to `ex:replicas "two"`.
4. Change `ex:platformTeam a ex:Team` to `ex:platformTeam a ex:Teem`.

| Change               | What the checker reports                                                       |
| -------------------- | ------------------------------------------------------------------------------ |
| Missing full stop    | `F0_first_graph.ttl:12: syntax error: expected '.' or '}' or ']' at end of ...` |
| Missing prefix       | `F0_first_graph.ttl:6: syntax error: Prefix "rdfs:" not bound`                 |
| Text instead of 1    | `fail ex:greeter ex:replicas: A service needs exactly one ex:replicas value...` |
| Misspelt class       | `fail ex:greeter ex:ownedBy: A service needs exactly one owner (ex:ownedBy)...` |

The first two are **syntax errors**. The file is not valid Turtle, so the checker cannot read the graph at all. A
missing full stop is reported at the start of the next statement, which is line 12 and not line 10. Look at the line
before the one in the message.

The last two are **validation failures**. The Turtle is valid, but the graph breaks a rule.

The misspelt class deserves a second look. Turtle accepts `ex:Teem` without complaint, because RDF lets anyone invent a
new class at any time. The team is now a member of a class that nobody else uses, so it is no longer an `ex:Team`. Only
the rule about owners notices the mistake. Module F4 comes back to this, and module F7 shows how to write rules that
catch it.

## Step 5: Do the exercise

Open [`exercise/F0_exercise.ttl`](exercise/F0_exercise.ttl). It has a second service, the translator, with two TODO
comments. Run the check on it:

```bash
python tools/check.py F0
```

Without `--target`, the checker validates your exercise:

```text
  fail     ex:translator ex:ownedBy: A service needs exactly one owner (ex:ownedBy), and the owner must be an ex:Team.
  fail     ex:translator ex:replicas: A service needs exactly one ex:replicas value: a whole number of at least 1, such as 2.
FAIL  F0-setup, exercise: 2 problems
```

Each line names the resource, the property and the rule that it breaks. Add one triple for each TODO, then run the check
again until it passes. If you are stuck, compare your file with [`solution/F0_solution.ttl`](solution/F0_solution.ttl).

## Step 6: Commit and open a pull request

Commit your change and push it to your fork:

```bash
git add part1-fundamentals/F0-setup/exercise/F0_exercise.ttl
git commit -m "F0: give the translator an owner and two replicas"
git push -u origin exercises/<your-name>
```

GitHub turns off Actions in a new fork. Open the **Actions** tab of your fork once and enable workflows. After that, the
course workflow runs on every push.

On GitHub, open a pull request in your fork from your branch to the `main` branch of your fork. The workflow runs
`tools/check.py` on every exercise that your branch changes, and the pull request shows a green or a red check. Ask
another participant to review the diff.

## Common mistakes

- Running the checker outside the virtual environment, so that Python cannot find `rdflib` or `pyshacl`.
- Running the checker from a folder other than the repository root. The paths in the commands are relative to the root.
- Fixing the line in a syntax error message instead of the line before it.
- Opening the pull request against the course repository. GitHub suggests it by default, so change the base repository
  to your fork.
- Working on `main`. Create your branch first.

## Exercise

1. Complete the two TODOs in `exercise/F0_exercise.ttl` until `python tools/check.py F0` passes.
2. Add a third service, `ex:spellChecker`, with a label, one replica and the platform team as its owner. Check again.
3. Commit both changes on your branch and look at the result of `git diff main`.

The solution for step 1 is in [`solution/F0_solution.ttl`](solution/F0_solution.ttl).

## Further reading

- [RDF 1.1 Turtle](https://www.w3.org/TR/turtle/), the W3C Recommendation for the syntax
- [rdflib documentation](https://rdflib.readthedocs.io/)
- [pySHACL](https://github.com/RDFLib/pySHACL)
