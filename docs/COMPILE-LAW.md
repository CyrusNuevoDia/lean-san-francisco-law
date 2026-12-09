# Compile official San Francisco code bodies to Lean

If you look up Housing Code §503, the index shows where to find the section. The body compiler goes one step further. It reads the section's paragraphs and tables from your local publisher HTML and puts them into Lean values you can import and use. You can, for example, ask for the body blocks whose clause path is `["a"]`.

The body compiler does not interpret those paragraphs. The checked-in ballot digest model shows a separate step: it translates two specific provisions into an executable test on supplied facts.

## Verify and compile the captured bodies

Install the pinned Lean toolchain and Python 3.10 or later. Save official downloads in the Git-ignored `.source-captures/` area by following [Capture and replay](CURRENT-EXPORT.md). The compiler verifies each file against the committed source digest and section positions. A download from another edition is not a substitute.

From the repository root, run:

```sh
python3 tools/compile_law.py check --include-planning-article-1-7
```

The command generates private `.lean` source files, checks all of them with Lean, and writes importable `.olean` files in the same ignored directory. It does not contact a website. Omit the option to compile only the 16 whole-collection downloads. Use `generate` instead of `check` if you only want the Lean source files. Repeating the same generation must produce the same bytes; it refuses to overwrite different contents in the same output directory. The manifest records each source and shard digest.

To inspect the source location, block order, clause paths, and compiled term for Housing Code §503, run:

```sh
python3 tools/compile_law.py inspect sf_building rid-0-0-0-53885 --include-planning-article-1-7
```

The output shows five labeled clauses, a continuation paragraph, and a separate history block. Add `--show-local-text` to display the captured words on your own computer. Do not paste the resulting prose into public logs or Git.

After the complete build, add the compiled output directory to `LEAN_PATH` and import the shard to query the actual terms. From the repository root:

```sh
body="$PWD/.source-captures/compiled-law-v1/2026-s-97/with-planning-article-1-7"
LEAN_PATH="$body:$PWD/.lake/build/lib/lean" lean "$body/sf_building_004.lean"
```

In a separate local Lean file you can import `sf_building_004`, open `SanFranciscoLaw.CapturedLaw`, and look up the section by anchor:

```lean
import sf_building_004
open SanFranciscoLaw.CapturedLaw

def housing503 : Option SanFranciscoLaw.CompiledSection :=
  sf_building_004.sections.find? (fun provision => provision.anchor == "rid-0-0-0-53885")
```

## Read the coverage numbers

| Pinned scope | Section headers | Unmarked headers with body blocks | Unmarked headers without a recognized body block | Marked deleted, reserved, or ordinance-list headers |
| --- | ---: | ---: | ---: | ---: |
| 16 whole collections | 10,720 | 9,614 | 140 | 966 |
| Planning Article 1.7 only | 41 | 34 | 2 | 5 |

These are observations about the exported material. A body block can be a paragraph, a subheading, or a table. The whole-collection exports produce 55,255 paragraph blocks and 668 table blocks. The compiler also retains history, publisher notes, and marked tombstones in distinct block types. It strips markup and normalizes whitespace rather than reproducing the printed layout. It keeps printed labels separately from inferred clause paths. Inferred paths follow common label patterns within a section; they are not findings about legal hierarchy. A blank entry can mean the publisher supplied no body in the section wrapper or the surviving material is outside the recognized block types. It does not establish repeal, absence, or a rule about incorporated material.

The full Comprehensive Ordinance List, spatial Zoning Maps inventory, and externally incorporated text are not compiled as section bodies. The rest of the Planning Code is outside the captured current text. This is not a complete account of the law in force or a substitute for the original documents.

## Run an executable rule

[Municipal Elections Code §515(b) and (d)](https://codelibrary.amlegal.com/codes/san_francisco/latest/sf_elections/0-0-0-202) supply the ballot digest example. Pass the body word count, excluding subsection titles; the days before the election when the digest was sent; and whether the committee determined that its scope or complexity requires extra length.

```sh
lake exe sf-law case digest 300 85 not-required
lake exe sf-law case digest 301 84 required
lake exe sf-law case digest 301 85 unknown
```

The first example meets both modeled conditions. In the second, the longer digest meets the length condition, but transmission is late. In the third, the unknown determination leaves length unresolved. These results do not check digest format, readability, other law, or how to calculate the deadline from dates.

Lean checks the arithmetic and exception behavior of the model, and checks that the two numerical inputs can be found in the corresponding clauses of the locally generated source term. Lean does not derive the interpretation from the English.
