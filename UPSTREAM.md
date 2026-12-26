# Upstream integration

## September 2026

This update ports selected changes from `demiangomez/geode` through
`fbfca0b` (upstream `master`, mirrored by this fork's `main`). The starting fork
revision was `86dd1c3`. The changes are grouped into commits on `dev`; this is a
selective integration, not a merge of upstream's complete history. Git may still
list the original upstream commits as absent even where their code was ported.

## Included

- Command timeouts and retries, bounded cluster checks, RINEX header normalization,
  longer GFZRNX timeouts, PPP exception fixes, archive summaries, station dates,
  and ASCII-compatible GAMIT station-info exports.
- The connected ETM fitting, parameter-management, visualization, and modular
  stacker changes; fit-window fixes; periodogram output; parallel plotting; and
  improved diagnostic logging. The old stacker import path remains available.
- PPP elevation residual storage and export, and event-date/stack-name indexes.
  Fresh SQL installs, Django migration 0034, and CLI initialization support the
  additive schema changes.
- Station HTML/PDF reports, KMZ export, and campaign planning, with optional PDF/map
  dependencies in the `reports` Pixi environment.
- Local editable installation in Pixi, recursive package/data discovery, CLI
  entry points, and backend Docker builds using this checkout's processing code.

## Fork decisions retained

- `.env` supplies database credentials; psycopg3 remains the database driver.
- Pixi, the single Compose deployment, Django/React integration, existing CI, and
  the fork's clustering compatibility changes remain in place.
- Relaxation defaults remain `[0.05, 1]`, with earthquake and jump spacing both
  at 3 days. Upstream's changed scientific defaults are not adopted implicitly.
- Quoted command arguments and argument lists remain supported.
- Antenna/radome identity is implemented with a separate combination catalog,
  preserving the model table, API IDs, and height conversions. CLI imports,
  station editing, and the web API enforce the pair. See the
  [antenna catalog guide](docs/usage/antenna-catalog.md).
- FixPlate saves bounded reference-frame provenance with atomic corrected
  stacks, per-epoch source identities, and a minimal GAMIT project identifier
  catalog. See [saved reference frames](docs/usage/reference-frames.md).
- Database calibration-value import and selection, full GAMIT project
  configuration management, and LLM-assisted metadata planning remain deferred.
  The reporting tools do not require those features.

## Validation

Use the repository environments:

```bash
pixi run lint
pixi run format:check
pixi run test
pixi run -e reports test geode/tests/test_reports.py
pixi run -e web test:api
pixi run -e docs docs:build
```

The tests include synthetic ETM fitting, subprocess behavior, station-info
round trips, PPP residual parsing, an isolated PostgreSQL schema/migration test,
HTML escaping, PDF/KMZ export, and offline campaign-planning checks. Database
tests create and shut down a temporary server using a local Unix socket.
The current [development workflow](docs/development/contributing.md) describes the Pixi environments.

The existing typecheck job remains informational and still reports issues; lint,
formatting, and runtime tests are separate checks. CLI help smoke tests also
verify that the installed commands load outside the checkout without a database
or a GNSS configuration file.

Real GAMIT/GFZRNX/GPSPACE processing, an operational Dispy cluster, and an actual
Docker deployment require their respective external tools and infrastructure.


## Fork maintenance after integration

The follow-up maintenance keeps Django on 5.2 LTS and reconciles its processing
model history in migration 0037. Empty and existing processing databases now
share one initialization command. Fresh migrations create no login accounts;
use the explicit administrator command.

At that revision, Docker and API tests shared the locked DRF 3.17 series.
Startup stops on migration failures, and readiness checks the actual
database/migration state. CI now includes the complete historical Django suite,
frontend and documentation builds, and a fresh Docker deployment smoke test.
The repaired Python audit found vulnerable dependencies that were updated;
public release and package publication automation has been removed from `dev`.
See [operations](docs/development/operations.md) for backup/restore and update procedures.

## November 2026: correctness and robust-fit memory

The fork's `main` was fast-forwarded from `33883a8` to upstream `643cb77`.
The first selective port to `dev` takes the following fixes from that range:

- `7f5fd65` and `0943193`: refresh cached RINEX headers and observations after
  conversion, windowing, decimation and constellation removal. Later header
  rewrites must preserve the processed observations. Successful edits to a
  separate output file leave the original object intact.
- `7f5fd65`: GPSPACE converts the current working RINEX file rather than reopening
  the original input. A validated short window remains valid when copied for
  processing, while initial input validation retains its duration requirement.
  The fork makes the upstream timeout increase configurable as `ppp_timeout`,
  defaulting to 900 seconds per attempt; timed-out commands retain two retries.
- `f54b93a`: extract coseismic offsets from the stored component layout instead
  of the relaxation count, which can be stale after decay removal. Empty,
  malformed or unfit coseismic parameters are excluded without changing the
  earthquake scoring model.
- `fcfd6b2`: store robust-fit weights as diagonal vectors instead of allocating
  an observation-by-observation matrix. Preserve the existing fit thresholds,
  uncertainty scaling, outlier flags and spectral diagnostics.

Regression coverage uses synthetic RINEX edits with a mocked GFZRNX boundary,
GPSPACE setup and subprocess timeout checks, flat and nested earthquake fit
records, and comparisons against the previous dense-weight fit equations.
The weight tests cover outliers, unequal weights, constraints and an exhausted
iteration budget, with an allocation check for linear weight storage.

These ports do not add PRIDE, GLS noise fitting, station merging or new product
selection. Those remain separate integrations requiring validation against the
fork's scientific and database contracts. Real GFZRNX/GPSPACE processing still
requires operational tools and representative observation data.

## November 23, 2026

The fork's `main` fast-forwarded 51 commits from `643cb77` to upstream
`fb5bdf8`. The following changes were selected for `dev`:

- Port `b19daa0` and `38de7bd` for plain compressed observations, short NOAA
  `.o.gz` names (for example, `test0010.26o.gz`), short-name ZIP, and long
  `.rnx.Z` and `.crx.Z` inputs. ZIP archives must contain one file so that
  separate observations cannot be concatenated. Route Hatanaka data through
  `crx2rnx` after decoding the outer compression layer. Existing long bzip2
  suffixes also select the proper decoder and retain their original extension.
  A failed decompressor or empty output stops the reader.
- Adapt `cc20859` for station-info imports. Upstream introduced its fixed-width
  file filter in the larger metadata-sync change `8a0fd96` (May 21), which was
  not merged into `dev`. At `fb5bdf8`, a mixed ABCD/IGM1 file targeting IGM1
  selected only IGM1 upstream, but the same rows supplied on standard input
  were both submitted as IGM1. The fork initially filtered by source station
  only in ScanArchive. Its shared parser now checks the source station field
  before assigning the requested station to a record. This covers fixed-width
  files and lists (including standard input), the web upload, and PlotETM's
  KML station metadata. Parsing without a target still returns all stations.
- Take the scalar `LocateRinex --solve_troposphere` argument fix from
  `9eee785`. The default GPSPACE mode remains 105.

Offline regressions exercise compressed input through the reader's header
boundary, multi-station station-info filtering, and explicit and default PPP
CLI arguments. On Gauss, compressed variants of NTUS RINEX 3 and DAEJ RINEX 2
observations produced byte-identical results to independent decompression with
the local GAMIT Hatanaka tool. This comparison ended before GFZRNX and GPSPACE.

## December 26, 2026

Reviewed upstream `fb5bdf8..3290b47` for selective integration into `dev`.

- Adapted `6524b1f` to the fork's single-station S-score cache. Extract one
  scalar per classification before replacing a stale record. A multi-value
  result fails before the deletion. This fork has no separate batch scan.
- Adapted `4fae216` to the shell's station-specific PNG output, `a63710c` to
  preserve constraint order during field interpolation and station mapping,
  and `a6a87e6` to handle negative or missing variance in plotted ellipses.
  The fork already restores both axis limits. The solve is unchanged.
- Reviewed the earlier `681a220` lookback change and upstream ADR-0027.
  Keep the existing 10-year PlotETM database default and the historical
  KML/KMZ observation-only catalogue. Explicit KML/KMZ lookbacks now reach
  the catalogue query. Resolve `-post_back library` to the modular library's
  five-year setting before dispatch. The legacy web API calls `pyETM` and
  `pyOkada.ScoreTable`, which independently queries five years of M ≥ 7
  history. See the [CLI guide](docs/usage/cli-reference.md).
- Defer the vertical-velocity prior, new earthquake constraints, GLS,
  stacker restructuring and VCE removal pending separate scientific review.
  RINGO block parsing (`4ca134e`) targets an absent RinexQC module.

`geode/tests/test_etm_upstream.py` covers the S-score cache, catalogue
windows, station order, uncertainty display and plot output folder using
offline fixtures.

### Reproducing the station sensitivity comparison

Fetch the fork's `main` history so Git can read the two reference files at
`3290b47`. From the repository root on `dev`, run
`pixi run --locked python tools/compare_etm_sensitivity.py`. The script reads
only JSON from that commit. It reuses the supplied epochs, design matrices,
inlier masks and observation sigmas in independent weighted fits. It neither
connects to a database nor runs the upstream network stacker.

| Vertical fit | Rate (mm/yr) | Formal sigma (mm/yr) | Largest fitted shift (mm) |
| --- | ---: | ---: | ---: |
| SAJA, full design | -2.042 | 0.242 | 0 |
| SAJA, omit 2010 Maule decay | +2.474 | 0.027 | 3.838 |
| SAJA, full design plus 2 mm/yr prior | -2.013 | 0.240 | 0.023 |
| IGM1, full design | +1.103 | 0.051 | 0 |
| IGM1, full design plus 2 mm/yr prior | +1.102 | 0.051 | 0.002 |

Shifts are relative to each station's full unregularized fit. The Maule
column tests the effect of shortening the SAJA lookback in isolation.
Its removal reverses the rate sign even though the formal sigma shrinks.
These sigmas assume independent observations. They omit correlated noise
and model choice. The two series alone cannot calibrate a network prior.
