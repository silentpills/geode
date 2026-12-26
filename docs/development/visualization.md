# Station event timeline design

This proposal extends **Station → Time Series** with a read-only timeline of
mechanical offsets, reference frame changes and earthquakes. A user could select
an antenna change and see whether the station model fitted it, even when another
event occurred on the same day. The current UI displays a plot and parameter
tables. The proposed timeline is a development design.

## Start with one station

Place the timeline between the plot and the existing offsets table. Reuse the
successful plot response. An additional time series request can run another
model fit. Keep all configuration actions in the existing table.

| View | Source | Interpretation |
| --- | --- | --- |
| Station and solution | Selected station API ID, PPP or GAMIT, and GAMIT stack | Identify the exact request that produced the plot. |
| Event position | `etm_params.jumps[].Year` and `DOY` | Use UTC year and day of year. Keep every same-day record. |
| Event label | Numeric `type` and server-provided `type_name` | Preserve unrecognized types. Display metadata as plain text. |
| Model state | `fit` | Report whether this jump is marked for fitting. It says nothing about statistical significance or network support. |
| Configuration | `action`, `relaxation` | Show the configuration action separately from fit state. Show all relaxation times in years. |

Use the full jump list and label its time span separately. The API passes the
requested date window to the PNG renderer and calls `pull_params()` separately.
Do not overlay markers on image pixels or assume the parameter list has been
cropped to the displayed range. Provide keyboard-accessible event buttons and
table rows with text states. Selecting either should highlight its counterpart.
Use a distinct position within a response to disambiguate equal dates.

## Integration points

- `web/frontend/src/pages/Station/TimeSeries.tsx` already calls
  `getStationTimeSeriesService` with `json=false`. Keep the plot and jump list
  together in one response state keyed by station, solution, stack and filters.
  Clear both on a new request or failure and ignore late responses. The current
  page updates the jumps conditionally, so a missing field can leave older rows.
- `web/frontend/src/interfaces/index.d.ts` declares `ConfigJumpData.type` as both
  number and string. Use the numeric API type with a separate `type_name`.
  Share a UTC date formatter with `web/frontend/src/components/TimeSeriesParams.tsx`,
  which currently converts local midnight to an ISO date.
- `web/backend/api/views.py` implements `GET /api/time-series/{station_api_id}`
  through `TimeSeries.list`. It uses the legacy `geode/pyETM.py` PPP and GAMIT
  models. The separate modular ETM stacker does not supply this response.

### JSON export and coverage

For an optional second stage, read the existing **Json** download locally.
It saves only the `time_series` member of the API response. Within that file,
`time_series.mjd` gives solution epochs in Modified Julian Days and
`Jumps[].jump_date.year`, `jump_date.doy` and `jump_type` identify offsets.
The export lacks the separate `etm_params` fit and action flags. Mark them
unavailable. An empty calendar week means no exported solution epochs that
week. It cannot establish missing RINEX files or receiver downtime.

## What a network view would require

Upstream's `geode/etm/visualization/station_event_timeline.py` at `3290b47`
reads a solved stacker and its event catalogue. Its matrix distinguishes
stations that resolve an amplitude from those constrained by neighbouring
stations. The single-station web API cannot reconstruct those roles, event
rejections, uncertainty estimates or displacement fields.

Before adding that view, validate the scientific model and export a versioned
result from an offline network solve. Include the run identity, model revision,
stack, frame, configuration and units. Key each result by network, station,
catalogue event ID and relaxation time. Preserve admission, rejection reason,
source role, separability and uncertainty as distinct fields. Serve paged
results under station access controls. Compare them with the same run's
upstream plot and logs before enabling the view. Avoid triggering a network
solve from a web request.

## Acceptance checks for an implementation

1. Compare timeline rows and table rows for PPP and two GAMIT stacks. Include
   leap day, day 366, duplicate dates, pre-record events and an empty jump list.
2. Switch stations during a slow response, change the date window and simulate
   a failed request. No prior station events should remain visible.
3. Check keyboard selection, text labels, a narrow viewport and markup in
   metadata. Opening or selecting events should send no API requests.
4. Run the [frontend and documentation checks](contributing.md#verification).

## Try the offline prototype

Open `tools/station-timeline.html` from your checkout in a browser. It starts
with synthetic events and works without a server. Select an event with its
number or the matching table button. Events 2 and 3 share leap day in 2020.
They retain their own labels and fit states. Open a local **Json** time series
download to inspect a station. Files stay in the browser. The preview accepts
up to 32 MiB and 1,000 events. A missing fit flag appears as unavailable.
