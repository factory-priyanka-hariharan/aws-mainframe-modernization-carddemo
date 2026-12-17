# AGENTS.md

Guidance for autonomous agents working in CardDemo, a sample mainframe credit card application (COBOL, CICS, VSAM, JCL, with optional Db2, IMS DB, and MQ modules). It exists to exercise mainframe discovery, migration, and modernization tooling. `README.md` holds the full inventory of transactions, programs, jobs, and datasets.

## Key facts before you start

- There is no local build, package manager, or automated test suite. Programs are compiled and run on a z/OS mainframe (or a rehost runtime such as Micro Focus or UniKix, see `samples/m2/`). You cannot run the application locally.
- The code intentionally mixes coding styles and patterns so it can stress analysis tools. Do not "normalize" style across programs unless asked.
- Keep changes small and focused. Do not reformat files you did not need to touch (see `CONTRIBUTING.md`).

## Repository layout

| Path | Contents |
| :--- | :--- |
| `app/cbl/` | COBOL programs. `CO*` = CICS online programs, `CB*` = batch programs, `CS*` = shared utilities (e.g. `CSUTLDTC` date validation) |
| `app/cpy/` | Copybooks: record layouts (`CV*`), common areas (`CO*`, `CS*`). `COCOM01Y` is the COMMAREA passed between all online programs |
| `app/bms/` | BMS map source for CICS screens; `app/cpy-bms/` holds the matching symbolic map copybooks |
| `app/jcl/` | Batch, data load, and utility jobs (`ACCTFILE`, `POSTTRAN`, `INTCALC`, ...) |
| `app/proc/`, `app/ctl/` | Cataloged procedures and control cards |
| `app/asm/`, `app/maclib/` | Assembler routines (`MVSWAIT`, `COBDATFT`) and macros |
| `app/csd/CARDDEMO.CSD` | CICS resource definitions (programs, transactions, mapsets, files) for DFHCSDUP |
| `app/data/ASCII/`, `app/data/EBCDIC/` | Sample data. EBCDIC files are binary mainframe datasets named by their target DSN |
| `app/scheduler/` | CA7 and Control-M schedule definitions for the batch flow |
| `app/app-authorization-ims-db2-mq/` | Optional module: pending authorizations (IMS DB, Db2, MQ). Has its own README |
| `app/app-transaction-type-db2/` | Optional module: transaction type maintenance in Db2. Has its own README |
| `app/app-vsam-mq/` | Optional module: account/date inquiry over MQ. Has its own README |
| `samples/jcl/`, `samples/proc/` | Sample compile JCL: `BATCMP` (batch), `CICCMP` (CICS), `CICDBCMP` (CICS + Db2), `IMSMQCMP` (IMS + MQ), `BMSCMP` (maps) |
| `scripts/` | Developer helper scripts that talk to a mainframe over FTP (see below) |
| `diagrams/` | Application flow and screen images used by the README |

Optional modules mirror the base layout (`cbl/`, `cpy/`, `bms/`, `jcl/`, `csd/`) plus `ddl/`, `dcl/` (Db2) and `ims/` (DBD/PSB).

## Setup, build, and run

All of these steps require mainframe access. Agents normally cannot perform them; describe them to the user instead.

1. Allocate PDS libraries under an HLQ (default `AWS.M2.CARDDEMO.{JCL,PROC,CBL,CPY,BMS,ASM,MACLIB}`, FB 80) and upload sources as text.
2. Upload `app/data/EBCDIC/*` in **binary** mode and run the initialization jobs listed in `README.md` (`DUSRSECJ`, `ACCTFILE`, `CARDFILE`, ..., `OPENFIL`).
3. Compile with the sample JCL in `samples/jcl/` adapted to the site.
4. Define CICS resources from `app/csd/CARDDEMO.CSD`, then start transaction `CC00` (users `ADMIN001` / `USER0001`, password `PASSWORD`).

### Helper scripts (`scripts/`)

These assume an FTP tunnel to a specific mainframe on `localhost:2121` and the `tnftp` client. They exit early if the tunnel is not running.

- `upld_module.sh <path> <TYPE>`: pads the file to 80 columns with `pad.awk` (rewrites it in place) and uploads it to `AWS.M2.CARDDEMO.<TYPE>(<member>)`.
- `remote_compile.sh`: submits `compile_batch.jcl.template` for a `.cbl` member. It also calls a `Makefile` that is not in this repo.
- `remote_submit.sh <file> .jcl`: submits one JCL job.
- `remote_refresh.sh`, `run_posting.sh`, `run_full_batch.sh`: submit job sequences using paths relative to `app/` (`jcl/...`).
- `git-addSrcVersionInfo.sh <file>`: stamps a version comment into a source file. It **deletes all local git tags** except `v2.0`; do not run it unless asked.

## Validating changes locally

There is no test suite or CI. Use these checks before opening a PR:

- **Column rules** (fixed-format source, 80-byte records): COBOL code lives in columns 8-72 (column 7 is the indicator: `*` comment, `-` continuation). JCL statements must fit in columns 1-71 with continuation in column 72. List lines over 80 characters in files you changed:
  ```sh
  awk 'length > 80 { print FILENAME ":" FNR ": " length }' <changed files>
  ```
  A few existing files (`COBSWAIT.cbl`, `WAITSTEP.jcl`, `READACCT.jcl`) already break this; do not add more.
- **Copybook impact**: when changing a copybook, find every consumer and keep record lengths unchanged unless the change requires it (lengths are documented in the record header comment, e.g. `CVACT01Y` = 300 bytes, and must match the dataset LRECL in `README.md` and JCL):
  ```sh
  grep -rn "COPY CVACT01Y" app/
  ```
- **Program wiring**: a new or renamed online program needs matching entries in the CSD (`DEFINE PROGRAM/TRANSACTION/MAPSET`), its BMS map and `cpy-bms` copybook, menu option copybooks (`COMEN02Y`, `COADM02Y`), and the README inventory tables.
- **Optional syntax check**: if GnuCOBOL is installed, batch programs without `EXEC CICS/SQL/DLI` can be syntax-checked approximately with `cobc -fsyntax-only --std=ibm -I app/cpy app/cbl/<PROGRAM>.cbl`. CICS, Db2, and IMS programs need their preprocessors and cannot be checked this way. The mainframe compile is the real gate.

## Coding conventions

- Program names are up to 8 characters, uppercase. Most online programs end in `C` and pair with a 4-character transaction ID and a BMS mapset of the same stem (`COSGN00C` / `CC00` / `COSGN00`). MQ-triggered programs without screens (`CODATE01`, `COACCT01`, `COPAUA0C`) have no mapset.
- Copybook names end in `Y` for data layouts (e.g. `CVACT01Y`). Keep the existing `*.cpy` / `*.CPY` and `*.cbl` / `*.CBL` casing of files you edit.
- Every source file starts with the Apache 2.0 header comment block. Keep it on edited files and add it to new files.
- Online programs are pseudo-conversational: they `EXEC CICS RETURN` with `TRANSID` and the `CARDDEMO-COMMAREA`, and navigate with `EXEC CICS XCTL`. Follow that pattern rather than holding conversational state.
- Use uppercase COBOL, `WS-` prefixes for working storage, and paragraph-per-function structure like the surrounding program.
- Sample EBCDIC data is binary: never open, re-encode, or reformat files under `app/data/EBCDIC/` or `*/data/EBCDIC/`. Edit ASCII samples only if asked, keeping fixed record widths.
- Keep the ASCII and EBCDIC samples consistent with their copybooks; record layouts are listed in the README dataset table.

## Pull requests

- Work against `main`. Describe the change and which programs, copybooks, JCL, and CSD entries it touches.
- Update `README.md` inventory tables and the relevant module README when adding or renaming transactions, programs, jobs, or datasets.
- Do not commit credentials, site-specific HLQs, or hostnames beyond the existing `AWS.M2.CARDDEMO` defaults.
- Security issues go to AWS vulnerability reporting, not public issues (see `CONTRIBUTING.md`).
