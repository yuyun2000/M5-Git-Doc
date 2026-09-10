M5UnitUnified Contributing

# Contributing

<details>
<summary>Relevant source files</summary>

The following files were used as context for generating this wiki page:

- [.github/ISSUE_TEMPLATE/bug-report.yml](.github/ISSUE_TEMPLATE/bug-report.yml)
- [.github/workflows/Arduino-Lint-Check.yml](.github/workflows/Arduino-Lint-Check.yml)
- [.github/workflows/clang-format-check.yml](.github/workflows/clang-format-check.yml)
- [.github/workflows/doxygen-gh-pages.yml](.github/workflows/doxygen-gh-pages.yml)

</details>



This page provides guidelines for contributing to the M5UnitUnified project, including submitting bug reports, creating pull requests, and understanding the automated validation process. For details about specific CI/CD workflows and their configurations, see [CI/CD Pipeline](#8.1). For information about code formatting rules and style enforcement, see [Code Standards](#8.2).

## Scope

This document covers:
- Bug reporting procedures and templates
- Pull request submission process
- Required validation checks
- Community interaction guidelines

## Getting Started

Before contributing, ensure you have:
- A GitHub account
- Git installed and configured
- PlatformIO or Arduino IDE set up for testing (see [Installation](#2.1))
- Familiarity with the library architecture (see [Library Architecture](#1.1))

All contributions must pass automated checks including code formatting, Arduino library linting, and must follow the project's coding standards.

## Contribution Workflow

```mermaid
graph TD
    START["Contributor Starts"]
    
    FORK["Fork Repository<br/>github.com/m5stack/M5UnitUnified"]
    CLONE["Clone Fork<br/>git clone"]
    BRANCH["Create Feature Branch<br/>git checkout -b feature/my-change"]
    
    CHANGE["Make Changes<br/>• Modify code<br/>• Add tests<br/>• Update docs"]
    
    FORMAT["Run clang-format<br/>clang-format -i **/*.cpp **/*.hpp"]
    BUILD["Test Build<br/>pio run -e m5stack-core"]
    TEST["Run Tests<br/>pio test"]
    
    COMMIT["Commit Changes<br/>git commit -m 'descriptive message'"]
    PUSH["Push to Fork<br/>git push origin feature/my-change"]
    
    PR["Create Pull Request<br/>Base: main<br/>Head: feature/my-change"]
    
    CHECK_FORMAT{".github/workflows/<br/>clang-format-check.yml"}
    CHECK_LINT{".github/workflows/<br/>Arduino-Lint-Check.yml"}
    
    CHECKS_PASS{"All Checks<br/>Pass?"}
    
    FIX["Fix Issues<br/>Push Updates"]
    
    REVIEW["Code Review<br/>by Maintainers"]
    
    APPROVE{"Approved?"}
    
    MERGE["Merge to main"]
    DEPLOY["Deploy Docs<br/>.github/workflows/<br/>doxygen-gh-pages.yml"]
    
    DONE["Contribution Complete"]
    
    START --> FORK
    FORK --> CLONE
    CLONE --> BRANCH
    BRANCH --> CHANGE
    CHANGE --> FORMAT
    FORMAT --> BUILD
    BUILD --> TEST
    TEST --> COMMIT
    COMMIT --> PUSH
    PUSH --> PR
    
    PR --> CHECK_FORMAT
    PR --> CHECK_LINT
    
    CHECK_FORMAT --> CHECKS_PASS
    CHECK_LINT --> CHECKS_PASS
    
    CHECKS_PASS -->|No| FIX
    FIX --> CHECK_FORMAT
    
    CHECKS_PASS -->|Yes| REVIEW
    
    REVIEW --> APPROVE
    APPROVE -->|No| FIX
    APPROVE -->|Yes| MERGE
    
    MERGE --> DEPLOY
    DEPLOY --> DONE
```

**Sources:** [.github/workflows/clang-format-check.yml:1-70](), [.github/workflows/Arduino-Lint-Check.yml:1-28](), [.github/workflows/doxygen-gh-pages.yml:1-27]()

## Bug Reports

### Using the Bug Report Template

Bug reports use a structured YAML template to ensure all necessary information is provided. The template is located at [.github/ISSUE_TEMPLATE/bug-report.yml]().

#### Required Information

| Field | Description | Required |
|-------|-------------|----------|
| **Description** | Clear and concise description of the bug | Yes |
| **To Reproduce** | Specific steps to reproduce the problem | Yes |
| **Expected Behavior** | What should happen instead | Yes |
| **Screenshots** | Visual evidence if applicable | No |
| **Environment** | OS, IDE version, library version | No |
| **Additional Context** | Any other relevant information | No |

#### Before Submitting

The bug report template includes a mandatory checklist defined in [.github/ISSUE_TEMPLATE/bug-report.yml:73-82]():

- ✅ Search for previous reports in the [issue tracker](https://github.com/m5stack/M5UnitUnified/issues?q=)
- ✅ Report contains all necessary details

#### Bug Report Structure

```mermaid
graph TB
    subgraph "Bug Report Template YAML"
        TEMPLATE[".github/ISSUE_TEMPLATE/<br/>bug-report.yml"]
        
        META["Metadata<br/>━━━━━━━━━━━━━<br/>name: Bug report<br/>labels: type:bug"]
        
        MARKDOWN["Markdown Section<br/>━━━━━━━━━━━━━<br/>Guidelines<br/>Forum redirect<br/>lines 11-16"]
        
        DESC["Textarea: Description<br/>━━━━━━━━━━━━━<br/>id: description<br/>required: true<br/>lines 18-23"]
        
        REPRO["Textarea: To Reproduce<br/>━━━━━━━━━━━━━<br/>id: reproduce<br/>Numbered steps<br/>required: true<br/>lines 25-35"]
        
        EXPECTED["Textarea: Expected Behavior<br/>━━━━━━━━━━━━━<br/>id: expected<br/>required: true<br/>lines 37-42"]
        
        SCREEN["Textarea: Screenshots<br/>━━━━━━━━━━━━━<br/>id: screenshots<br/>required: false<br/>lines 44-49"]
        
        ENV["Textarea: Environment<br/>━━━━━━━━━━━━━<br/>id: information<br/>OS, IDE, Version<br/>lines 51-65"]
        
        CONTEXT["Textarea: Additional Context<br/>━━━━━━━━━━━━━<br/>id: additional<br/>required: false<br/>lines 67-72"]
        
        CHECK["Checkboxes: Issue Checklist<br/>━━━━━━━━━━━━━<br/>id: checklist<br/>Search previous<br/>Contains details<br/>lines 73-82"]
    end
    
    TEMPLATE --> META
    TEMPLATE --> MARKDOWN
    TEMPLATE --> DESC
    TEMPLATE --> REPRO
    TEMPLATE --> EXPECTED
    TEMPLATE --> SCREEN
    TEMPLATE --> ENV
    TEMPLATE --> CONTEXT
    TEMPLATE --> CHECK
```

**Sources:** [.github/ISSUE_TEMPLATE/bug-report.yml:1-83]()

### When to Use Issues vs Forums

As noted in [.github/ISSUE_TEMPLATE/bug-report.yml:13-16]():

**Use GitHub Issues for:**
- Known defects in code
- Reproducible bugs with specific steps
- Feature requests backed by use cases

**Use Community Forums for:**
- Troubleshooting projects
- "How do I..." questions
- General support
- UIFLOW-related questions at https://community.m5stack.com

## Pull Request Process

### Code Formatting Requirements

All code must pass `clang-format` validation using version 13 with the project's `.clang-format` configuration. The CI workflow runs on:

**Trigger Paths** (from [.github/workflows/clang-format-check.yml:6-32]()):
- Push to any branch (except version tags)
- Pull requests
- Manual workflow dispatch

**Checked Directories** (from [.github/workflows/clang-format-check.yml:46-54]()):

| Path | Exclusions |
|------|------------|
| `src` | None |
| `pio_project/test` | None |
| `examples/Basic` | None |

**File Pattern** (from [.github/workflows/clang-format-check.yml:4]()): 
```
^.*\.((((c|C)(c|pp|xx|\+\+)?$)|((h|H)h?(pp|xx|\+\+)?$))|(inl|ino|pde|proto|cu))$
```

This includes: `.c`, `.cpp`, `.cc`, `.h`, `.hpp`, `.hh`, `.inl`, `.ino`, `.pde`

### Arduino Library Compliance

Pull requests must pass Arduino library linting with strict compliance (from [.github/workflows/Arduino-Lint-Check.yml:23-27]()):

```yaml
uses: arduino/arduino-lint-action@v2
with:
  library-manager: update
  compliance: strict
  project-type: all
```

This validates:
- `library.properties` format and metadata
- Directory structure conventions
- Header inclusion patterns
- Example sketch validity

### CI Pipeline Validation

```mermaid
graph LR
    subgraph "PR Triggers"
        PUSH["Push Event<br/>branches: any<br/>paths: source files"]
        PR["Pull Request<br/>branches: main/master<br/>paths: source files"]
        MANUAL["workflow_dispatch<br/>Manual trigger"]
    end
    
    subgraph "Formatting Check"
        FORMAT_JOB["Job: formatting-check<br/>runs-on: ubuntu-latest"]
        
        CHECKOUT_F["actions/checkout@v4<br/>ref: PR head SHA"]
        
        MATRIX["Strategy Matrix<br/>━━━━━━━━━━━━━<br/>src/<br/>pio_project/test/<br/>examples/Basic/"]
        
        CLANG_ACTION["jidicula/clang-format-action@v4.10.2<br/>━━━━━━━━━━━━━<br/>clang-format-version: 13<br/>include-regex: INCLUDE_REGEX<br/>exclude-regex: per-path"]
    end
    
    subgraph "Lint Check"
        LINT_JOB["Job: lint<br/>runs-on: ubuntu-latest"]
        
        CHECKOUT_L["actions/checkout@v4"]
        
        LINT_ACTION["arduino/arduino-lint-action@v2<br/>━━━━━━━━━━━━━<br/>library-manager: update<br/>compliance: strict<br/>project-type: all"]
    end
    
    subgraph "Concurrency Control"
        GROUP["group: workflow-ref<br/>cancel-in-progress: true"]
    end
    
    PUSH --> FORMAT_JOB
    PR --> FORMAT_JOB
    MANUAL --> FORMAT_JOB
    
    PUSH --> LINT_JOB
    PR --> LINT_JOB
    MANUAL --> LINT_JOB
    
    FORMAT_JOB --> CHECKOUT_F
    CHECKOUT_F --> MATRIX
    MATRIX --> CLANG_ACTION
    
    LINT_JOB --> CHECKOUT_L
    CHECKOUT_L --> LINT_ACTION
    
    FORMAT_JOB -.controlled by.-> GROUP
    LINT_JOB -.controlled by.-> GROUP
    
    CLANG_ACTION -->|Pass| SUCCESS_F["✓ Formatting Valid"]
    CLANG_ACTION -->|Fail| FAILURE_F["✗ Formatting Issues"]
    
    LINT_ACTION -->|Pass| SUCCESS_L["✓ Library Compliant"]
    LINT_ACTION -->|Fail| FAILURE_L["✗ Library Issues"]
```

**Sources:** [.github/workflows/clang-format-check.yml:1-70](), [.github/workflows/Arduino-Lint-Check.yml:1-28]()

### Concurrency Control

Both workflows implement concurrency control to prevent duplicate runs (from [.github/workflows/clang-format-check.yml:38-40]() and [.github/workflows/Arduino-Lint-Check.yml:13-15]()):

```yaml
concurrency:
  group: ${{ github.workflow }}-${{ github.ref }}
  cancel-in-progress: true
```

This ensures that if you push multiple commits rapidly, only the latest commit's checks run, canceling previous in-progress checks for the same branch.

## Documentation Updates

### Automatic Deployment

When releases are published, Doxygen documentation is automatically generated and deployed to GitHub Pages via [.github/workflows/doxygen-gh-pages.yml]().

**Deployment Configuration:**

| Parameter | Value |
|-----------|-------|
| **Trigger** | `release`, `workflow_dispatch` |
| **Action** | `m5stack/M5Utility/.github/actions/doxygen@develop` |
| **Doxygen Version** | 1.11.0 |
| **Target Branch** | `gh-pages` |
| **Output Folder** | `docs/html` |
| **Config File** | `docs/Doxyfile` |

From [.github/workflows/doxygen-gh-pages.yml:18-26]():

```yaml
- name: Make document
  uses: m5stack/M5Utility/.github/actions/doxygen@develop
  with:
    doxygen_version: 1.11.0
    github_token: ${{ secrets.GITHUB_TOKEN }}
    branch: gh-pages
    folder: docs/html
    config_file: docs/Doxyfile
```

### When to Update Documentation

Update documentation when:
- Adding new public API methods
- Changing function signatures
- Adding new unit classes
- Modifying behavior of existing features
- Adding examples

Doxygen comments should follow the project's documentation standards (see [Code Standards](#8.2)).

## Submission Checklist

Before submitting a pull request:

### Code Quality
- [ ] All code formatted with `clang-format` version 13
- [ ] Builds successfully on target boards
- [ ] No compiler warnings with `-Wall -Wextra -Werror`
- [ ] All existing tests pass
- [ ] New tests added for new features

### Documentation
- [ ] Public APIs have Doxygen comments
- [ ] Complex logic includes inline comments
- [ ] README updated if adding new unit support
- [ ] Examples updated or added if API changes

### Testing
- [ ] Manually tested on real hardware if possible
- [ ] Unit tests cover new code paths
- [ ] No memory leaks or resource exhaustion

### Compliance
- [ ] Passes `clang-format-check` workflow
- [ ] Passes `Arduino-Lint-Check` workflow
- [ ] Commit messages are descriptive
- [ ] Branch is up-to-date with `main`

## Community Guidelines

### Communication Channels

| Purpose | Channel | URL |
|---------|---------|-----|
| Bug Reports | GitHub Issues | https://github.com/m5stack/M5UnitUnified/issues |
| Feature Requests | GitHub Issues | https://github.com/m5stack/M5UnitUnified/issues |
| General Questions | M5Stack Community | https://community.m5stack.com |
| UIFLOW Support | M5Stack UIFLOW Board | https://community.m5stack.com/category/5/uiflow |

### Code of Conduct

- Be respectful and constructive
- Provide reproducible examples for bug reports
- Test your changes thoroughly before submission
- Respond to review feedback promptly
- Credit others' work appropriately

### Response Times

Contributors should expect:
- **Initial PR review:** 1-2 weeks
- **Bug report acknowledgment:** 3-5 business days
- **Feature request evaluation:** 2-4 weeks

Maintainers prioritize:
1. Critical bugs affecting many users
2. PRs with tests and documentation
3. Features aligned with project roadmap
4. Community-requested enhancements

## Getting Help

If you encounter issues during contribution:

1. **Check existing issues:** Search [the issue tracker](https://github.com/m5stack/M5UnitUnified/issues?q=) for similar problems
2. **Review CI logs:** Failed checks include detailed error messages
3. **Ask on forums:** https://community.m5stack.com for general troubleshooting
4. **Reference examples:** Study `examples/` directory for patterns
5. **Read related docs:** See [Testing](#7) and [Development Guide](#8) sections

**Sources:** [.github/workflows/clang-format-check.yml:1-70](), [.github/workflows/Arduino-Lint-Check.yml:1-28](), [.github/workflows/doxygen-gh-pages.yml:1-27](), [.github/ISSUE_TEMPLATE/bug-report.yml:1-83]()
