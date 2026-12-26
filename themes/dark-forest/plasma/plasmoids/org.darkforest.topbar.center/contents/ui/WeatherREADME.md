# Dark Forest Top Bar Weather Module

The weather indicator now lives in the center top-bar applet immediately to the
right of the clock/date, between the clock and the right stereo visualizer.
Existing weather configuration keys live in the center applet configuration;
on first load after the move, valid legacy values from the tray applet's old
`weatherLatitude` / `weatherLongitude` / `weatherLocationName` keys are
migrated once into the center applet config and the legacy keys are left
untouched. All other weather keys keep the same names.

## Provider and attribution

Weather data is provided by [Open-Meteo](https://open-meteo.com/) through its
public HTTPS forecast API (`https://api.open-meteo.com/v1/forecast`). No API
key, account, or third-party application is used.

- Free non-commercial API limits published by Open-Meteo: fewer than
  10,000 calls per day, 5,000 per hour, and 600 per minute per IP/application.
- The response headers also report a rolling per-minute limit (observed:
  `X-RateLimit-Limit: 600` over a 60 second window).
- Open-Meteo data and place-search results are licensed under CC BY 4.0;
  attribution "Weather data and place search by Open-Meteo.com" is shown in
  the weather popup footer, with attribution in the tooltip as well.

## Location, search, and privacy

Location is explicit and opt-in; no location is hardcoded, inferred, or
obtained from device/geolocation services. Users can configure or change it
directly from the weather popup:

1. Open the weather popup and choose **Configure location** / **Change location**.
2. Search for a city or place name; Open-Meteo geocoding returns up to five
   disambiguated results (`name`, `admin1`, `country`). No result is selected
   automatically; the user must click a result or focus it with Arrow keys and
   press Enter.
3. Alternatively choose **Enter coordinates instead**, enter approximate
   latitude/longitude and an optional local label, then **Save location**.
4. **Cancel** returns to the forecast without changing anything; **Clear
   location** removes the saved coordinates and returns to the unconfigured
   state.

Search is debounced (400 ms), requires at least two characters, cancels
in-flight requests when the query or mode changes, and stops completely when
the popup is closed or the weather module is disabled/inactive. Search
failures show empty, malformed, timeout, HTTP, and offline states with a Retry
action; no arbitrary result is silently chosen.

The existing weather configuration key names are reused in the center applet
configuration; units and refresh interval are preserved when saving or clearing
a location, and `writeConfig()` persists the change through Plasma's applet
configuration API. The legacy tray-applet keys are migrated once (a hidden
`weatherLegacyMigrated` flag prevents re-import after clearing). Plasma stores
the keys in the center applet's runtime configuration group; concrete
containment and applet identifiers are machine-specific and intentionally
omitted:

```ini
weatherEnabled=true
weatherLocationName=Your label
weatherLatitude=00.000
weatherLongitude=00.000
weatherUnits=metric
weatherRefreshMinutes=15
```

- `weatherLatitude` and `weatherLongitude` are approximate coordinates; both
  must be set and in valid ranges (`-90..90`, `-180..180`). Leave them empty
  to keep the module in its unconfigured placeholder state. Geocoding results
  are saved rounded to 3 decimal places.
- `weatherLocationName` is a local display label only; it is never sent to the
  provider.
- **Network requests:** HTTPS GET to `https://api.open-meteo.com/v1/forecast`
  containing the configured latitude/longitude rounded to 3 decimal places,
  requested weather fields, `forecast_days=3`, `timezone=auto`, and unit
  selectors (`celsius`, `kmh`, `mm`); plus HTTPS GET to
  `https://geocoding-api.open-meteo.com/v1/search` with only `name`, `count=5`,
  a two-letter UI language, and `format=json` when the user searches in the
  location editor. The location label is not transmitted.
- Open-Meteo can also see the client's IP address as part of any HTTPS
  connection. No API key, account, device identifier, precise device location,
  samples, history, or analytics are sent.

## Data, refresh, cache, and failures

- Fetches current conditions and three daily forecast rows asynchronously with
  QML `XMLHttpRequest`; there is no external process, daemon, backend, or
  package.
- Default refresh interval: 15 minutes (clamped to 5–60 minutes). Requests stop
  while the center applet is hidden and no request is made when weather is
  disabled or coordinates are unconfigured.
- Uses a manual timeout timer (10 seconds) because this QML runtime does not
  expose `XMLHttpRequest.timeout`.
- Bounded in-memory cache only: one current observation plus up to three
  daily rows; nothing is persisted to disk.
- On a failed refresh, cached values are immediately marked stale and are not
  shown as current observations. Retries use bounded exponential backoff
  (1, 2, 4, 8 minutes, then capped at the refresh interval).
- Malformed JSON, missing/invalid current fields, HTTP errors, timeouts, and
  network errors show clear unavailable/error states. Valid zero values (0°C,
  0% precipitation probability, 0 km/h wind) are displayed as zero, never as
  unavailable.
