<!--
Thanks for contributing to CardDemo. Please fill in every section below.
Delete any guidance comments and checklist items that do not apply.
See CONTRIBUTING.md for the full contribution process.
-->

## Description

<!-- What does this PR change, and why? Summarize the problem and the approach in a few sentences. -->

### Related issue

<!-- Link the issue this PR addresses (e.g. "Fixes #123"). For significant work, open an issue first. -->

### Type of change

- [ ] Bug fix (non-breaking change that fixes an issue)
- [ ] New feature or optional module (non-breaking change that adds functionality)
- [ ] Breaking change (changes record layouts, copybooks, file definitions, or job sequence that existing installs depend on)
- [ ] Documentation only
- [ ] Build, scripts, or scheduler definitions (`scripts/`, `samples/`, `app/scheduler/`)

## Components affected

<!-- Check every area touched. List program, copybook, map, or job names where relevant. -->

- [ ] Online CICS programs (`app/cbl`, `COxxxxxC`)
- [ ] Batch programs (`app/cbl`, `CBxxxxxC`)
- [ ] Copybooks / record layouts (`app/cpy`, `app/cpy-bms`)
- [ ] BMS maps (`app/bms`)
- [ ] JCL / PROCs (`app/jcl`, `app/proc`)
- [ ] CICS resource definitions (`app/csd`)
- [ ] Assembler / macros (`app/asm`, `app/maclib`)
- [ ] Sample data (`app/data/ASCII`, `app/data/EBCDIC`)
- [ ] Optional module: Db2 Transaction Type Mgmt (`app/app-transaction-type-db2`)
- [ ] Optional module: IMS-DB2-MQ Authorizations (`app/app-authorization-ims-db2-mq`)
- [ ] Optional module: VSAM-MQ (`app/app-vsam-mq`)
- [ ] Documentation (`README.md`, module READMEs, `diagrams/`)

Programs / copybooks / jobs changed:

<!-- e.g. COACTUPC, CVACT01Y, POSTTRAN -->

## Testing done

<!--
Describe how you verified this change and in which environment
(e.g. z/OS with CICS TS x.y, AWS Mainframe Modernization, Micro Focus / Rocket Enterprise Server).
Include compile return codes, job return codes, and screenshots or SYSOUT excerpts where useful.
-->

Environment:

- [ ] All changed programs compile cleanly (RC 0 or 4, warnings explained below)
- [ ] Online changes: exercised the affected screens via `CC00` as `ADMIN001` and/or `USER0001` after `CEMT SET PROG(...) NEWCOPY`
- [ ] Batch changes: ran the affected jobs (or the full batch sequence from the README) and checked return codes and output datasets
- [ ] Copybook changes: recompiled every program that includes the changed copybook
- [ ] Data changes: ASCII and EBCDIC files are both updated and record lengths match the copybook / README tables
- [ ] Optional modules: tested with the required subsystem (Db2 / IMS / MQ) or noted below why not
- [ ] Not tested on a mainframe (explain why and what was verified instead)

Details:

<!-- Steps you ran and what you observed. -->

## Impact and compatibility

<!--
Call out anything reviewers or installers need to know:
- Changes to VSAM / file record lengths or keys (dataset redefinition or data reload required?)
- New or changed CICS resources (programs, transactions, mapsets, files) that must be defined or installed
- Changes to job order in the installation or batch sequence
- New datasets, GDG bases, Db2 objects, IMS DBDs/PSBs, or MQ queues
-->

## Documentation

- [ ] README / module README updated (installation steps, job tables, application inventory) if behavior or setup changed
- [ ] No documentation changes needed

## Additional context

<!-- Screenshots of 3270 screens, design notes, follow-up work, or anything else reviewers should know. -->

## Checklist

- [ ] Branch is up to date with `main`
- [ ] Changes are focused on a single concern (no unrelated reformatting of source members)
- [ ] COBOL / JCL source keeps fixed-format 80-column layout (sequence and indicator areas preserved)
- [ ] No credentials, real customer data, or environment-specific HLQs/hostnames were added
- [ ] I confirm my contribution is made under the terms of the repository's `LICENSE` file
