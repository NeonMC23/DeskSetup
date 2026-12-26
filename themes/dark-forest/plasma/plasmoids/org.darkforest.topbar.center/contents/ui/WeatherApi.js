// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

.pragma library

var defaultEndpoint = "https://api.open-meteo.com/v1/forecast"
var geocodeEndpoint = "https://geocoding-api.open-meteo.com/v1/search"

function normalizeUnits(units) {
    var s = units === undefined || units === null ? "" : String(units).trim().toLowerCase();
    return s === "imperial" ? "imperial" : "metric";
}

function clampRefreshMinutes(value) {
    var n = Number(value);
    if (!Number.isFinite(n)) {
        return 15;
    }
    return Math.max(5, Math.min(60, Math.round(n)));
}

function refreshIntervalMs(minutes) {
    return clampRefreshMinutes(minutes) * 60000;
}

function parseCoordinate(value, limit) {
    if (value === null || value === undefined || typeof value === "boolean") {
        return null;
    }
    var text = String(value).trim();
    if (text.length === 0) {
        return null;
    }
    var n = Number(text);
    if (!Number.isFinite(n) || n < -limit || n > limit) {
        return null;
    }
    return n;
}

function parseLocation(latitude, longitude) {
    var lat = parseCoordinate(latitude, 90);
    var lon = parseCoordinate(longitude, 180);
    return {
        valid: lat !== null && lon !== null,
        latitude: lat,
        longitude: lon
    };
}

function roundCoordinate(value) {
    var rounded = Math.round(Number(value) * 1000) / 1000;
    if (rounded === 0) {
        rounded = 0;
    }
    return rounded;
}

function formatCoordinate(value) {
    return String(roundCoordinate(value));
}

function buildForecastUrl(endpoint, latitude, longitude) {
    var location = parseLocation(latitude, longitude);
    if (!location.valid) {
        return "";
    }
    var base = endpoint === undefined || endpoint === null || String(endpoint).length === 0
        ? defaultEndpoint
        : String(endpoint);
    var separator = base.indexOf("?") === -1 ? "?" : "&";
    var currentFields = "temperature_2m,relative_humidity_2m,apparent_temperature,is_day,precipitation,weather_code,wind_speed_10m";
    var dailyFields = "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max";
    var params = [
        "latitude=" + encodeURIComponent(formatCoordinate(location.latitude)),
        "longitude=" + encodeURIComponent(formatCoordinate(location.longitude)),
        "current=" + encodeURIComponent(currentFields),
        "daily=" + encodeURIComponent(dailyFields),
        "forecast_days=3",
        "timezone=auto",
        "temperature_unit=celsius",
        "wind_speed_unit=kmh",
        "precipitation_unit=mm"
    ];
    return base + separator + params.join("&");
}

function finiteNumber(value) {
    if (typeof value !== "number" || !Number.isFinite(value)) {
        return null;
    }
    return value;
}

function numericOrNull(value) {
    if (value === null || value === undefined || typeof value === "boolean" || value === "") {
        return null;
    }
    var n = Number(value);
    return Number.isFinite(n) ? n : null;
}

function parseDaily(daily) {
    var days = [];
    if (!daily || typeof daily !== "object" || Array.isArray(daily)) {
        return days;
    }
    var times = daily.time;
    var codes = daily.weather_code;
    var maxs = daily.temperature_2m_max;
    var mins = daily.temperature_2m_min;
    var probs = daily.precipitation_probability_max;
    if (!Array.isArray(times) || !Array.isArray(codes) || !Array.isArray(maxs) || !Array.isArray(mins)) {
        return days;
    }
    var count = Math.min(times.length, codes.length, maxs.length, mins.length, 16);
    for (var i = 0; i < count && days.length < 3; ++i) {
        var date = times[i];
        var code = finiteNumber(codes[i]);
        var max = finiteNumber(maxs[i]);
        var min = finiteNumber(mins[i]);
        if (typeof date !== "string" || date.length === 0
            || code === null || code < 0 || code > 99
            || max === null || min === null) {
            continue;
        }
        var probability = null;
        if (Array.isArray(probs)) {
            var p = finiteNumber(probs[i]);
            if (p !== null) {
                probability = Math.max(0, Math.min(100, p));
            }
        }
        days.push({
            date: date,
            weatherCode: Math.round(code),
            maxC: max,
            minC: min,
            precipitationProbability: probability
        });
    }
    return days;
}

function parseForecastResponse(text) {
    if (typeof text !== "string" || text.length === 0 || text.length > 250000) {
        return { ok: false, error: "malformed" };
    }
    var root;
    try {
        root = JSON.parse(text);
    } catch (e) {
        return { ok: false, error: "malformed" };
    }
    if (!root || typeof root !== "object" || Array.isArray(root) || root.error === true) {
        return { ok: false, error: "malformed" };
    }
    var cur = root.current;
    if (!cur || typeof cur !== "object" || Array.isArray(cur)) {
        return { ok: false, error: "malformed" };
    }
    var temperature = finiteNumber(cur.temperature_2m);
    var code = finiteNumber(cur.weather_code);
    if (temperature === null || code === null || code < 0 || code > 99) {
        return { ok: false, error: "malformed" };
    }
    var isDay = 1;
    if (cur.is_day === 0 || cur.is_day === false) {
        isDay = 0;
    } else if (cur.is_day === 1 || cur.is_day === true) {
        isDay = 1;
    }
    var apparent = finiteNumber(cur.apparent_temperature);
    var humidity = finiteNumber(cur.relative_humidity_2m);
    if (humidity !== null) {
        humidity = Math.max(0, Math.min(100, humidity));
    }
    var precipitation = finiteNumber(cur.precipitation);
    if (precipitation !== null && precipitation < 0) {
        precipitation = null;
    }
    var wind = finiteNumber(cur.wind_speed_10m);
    if (wind !== null && wind < 0) {
        wind = null;
    }
    return {
        ok: true,
        data: {
            current: {
                time: typeof cur.time === "string" ? cur.time : "",
                temperatureC: temperature,
                apparentC: apparent,
                humidity: humidity,
                precipitationMm: precipitation,
                weatherCode: Math.round(code),
                isDay: isDay,
                windSpeedKmh: wind
            },
            daily: parseDaily(root.daily),
            latitude: finiteNumber(root.latitude),
            longitude: finiteNumber(root.longitude),
            timezone: typeof root.timezone === "string" ? root.timezone : ""
        }
    };
}

function weatherInfo(code, isDay) {
    var night = isDay === 0 || isDay === false;
    var value = Math.round(Number(code));
    switch (value) {
    case 0:
        return { icon: night ? "weather-clear-night-symbolic" : "weather-clear-symbolic", condition: "Clear" };
    case 1:
        return { icon: night ? "weather-few-clouds-night-symbolic" : "weather-few-clouds-symbolic", condition: "Mainly clear" };
    case 2:
        return { icon: night ? "weather-clouds-night-symbolic" : "weather-clouds-symbolic", condition: "Partly cloudy" };
    case 3:
        return { icon: "weather-overcast-symbolic", condition: "Overcast" };
    case 45:
        return { icon: "weather-fog-symbolic", condition: "Fog" };
    case 48:
        return { icon: "weather-fog-symbolic", condition: "Rime fog" };
    case 51:
        return { icon: "weather-showers-scattered-symbolic", condition: "Light drizzle" };
    case 53:
        return { icon: "weather-showers-scattered-symbolic", condition: "Drizzle" };
    case 55:
        return { icon: "weather-showers-scattered-symbolic", condition: "Dense drizzle" };
    case 56:
        return { icon: "weather-freezing-rain-symbolic", condition: "Light freezing drizzle" };
    case 57:
        return { icon: "weather-freezing-rain-symbolic", condition: "Dense freezing drizzle" };
    case 61:
        return { icon: "weather-showers-scattered-symbolic", condition: "Light rain" };
    case 63:
        return { icon: "weather-showers-symbolic", condition: "Rain" };
    case 65:
        return { icon: "weather-showers-symbolic", condition: "Heavy rain" };
    case 66:
        return { icon: "weather-freezing-rain-symbolic", condition: "Light freezing rain" };
    case 67:
        return { icon: "weather-freezing-rain-symbolic", condition: "Heavy freezing rain" };
    case 71:
        return { icon: "weather-snow-symbolic", condition: "Light snow" };
    case 73:
        return { icon: "weather-snow-symbolic", condition: "Snow" };
    case 75:
        return { icon: "weather-snow-symbolic", condition: "Heavy snow" };
    case 77:
        return { icon: "weather-snow-symbolic", condition: "Snow grains" };
    case 80:
        return { icon: "weather-showers-scattered-symbolic", condition: "Light rain showers" };
    case 81:
        return { icon: "weather-showers-symbolic", condition: "Rain showers" };
    case 82:
        return { icon: "weather-showers-symbolic", condition: "Violent rain showers" };
    case 85:
        return { icon: "weather-snow-symbolic", condition: "Light snow showers" };
    case 86:
        return { icon: "weather-snow-symbolic", condition: "Snow showers" };
    case 95:
        return { icon: "weather-storm-symbolic", condition: "Thunderstorm" };
    case 96:
        return { icon: "weather-hail-symbolic", condition: "Thunderstorm with light hail" };
    case 99:
        return { icon: "weather-hail-symbolic", condition: "Thunderstorm with heavy hail" };
    default:
        return { icon: "weather-none-available-symbolic", condition: "Unknown" };
    }
}

function weatherIcon(code, isDay) {
    return weatherInfo(code, isDay).icon;
}

function conditionText(code) {
    return weatherInfo(code, 1).condition;
}

function roundTemperature(celsius, units) {
    var c = numericOrNull(celsius);
    if (c === null) {
        return null;
    }
    var value = normalizeUnits(units) === "imperial" ? c * 9 / 5 + 32 : c;
    var rounded = Math.round(value);
    return rounded === 0 ? 0 : rounded;
}

function formatTemperatureShort(celsius, units) {
    var rounded = roundTemperature(celsius, units);
    return rounded === null ? "—" : String(rounded) + "°";
}

function formatTemperatureWithUnit(celsius, units) {
    var rounded = roundTemperature(celsius, units);
    if (rounded === null) {
        return "—";
    }
    return String(rounded) + "°" + (normalizeUnits(units) === "imperial" ? "F" : "C");
}

function formatPrecipProbability(value) {
    var n = numericOrNull(value);
    if (n === null) {
        return "—";
    }
    return Math.round(Math.max(0, Math.min(100, n))) + "%";
}

function formatWind(kmh, units) {
    var n = numericOrNull(kmh);
    if (n === null) {
        return "—";
    }
    if (normalizeUnits(units) === "imperial") {
        return Math.round(Math.max(0, n) * 0.621371) + " mph";
    }
    return Math.round(Math.max(0, n)) + " km/h";
}

function parseIsoDate(iso) {
    if (typeof iso !== "string") {
        return null;
    }
    var match = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
    if (!match) {
        return null;
    }
    var date = new Date(Number(match[1]), Number(match[2]) - 1, Number(match[3]), 12, 0, 0);
    if (Number.isNaN(date.getTime())) {
        return null;
    }
    return date;
}

function normalizeLanguage(value) {
    var text = value === undefined || value === null ? "" : String(value).trim().toLowerCase();
    var match = /^([a-z]{2})(?:[_-]|$)/.exec(text);
    return match ? match[1] : "en";
}

function buildGeocodeUrl(endpoint, query, language, maxResults) {
    var text = query === undefined || query === null ? "" : String(query).trim();
    if (text.length < 2 || text.length > 100) {
        return "";
    }
    var base = endpoint === undefined || endpoint === null || String(endpoint).length === 0
        ? geocodeEndpoint
        : String(endpoint);
    var separator = base.indexOf("?") === -1 ? "?" : "&";
    var countValue = Number(maxResults);
    var count = Number.isFinite(countValue) ? Math.max(1, Math.min(8, Math.round(countValue))) : 5;
    var params = [
        "name=" + encodeURIComponent(text),
        "count=" + count,
        "language=" + encodeURIComponent(normalizeLanguage(language)),
        "format=json"
    ];
    return base + separator + params.join("&");
}

function parseGeocodeResponse(text) {
    if (typeof text !== "string" || text.length === 0 || text.length > 250000) {
        return { ok: false, error: "malformed" };
    }
    var root;
    try {
        root = JSON.parse(text);
    } catch (e) {
        return { ok: false, error: "malformed" };
    }
    if (!root || typeof root !== "object" || Array.isArray(root) || root.error === true) {
        return { ok: false, error: "malformed" };
    }
    if (root.results === undefined || root.results === null) {
        return { ok: true, results: [] };
    }
    if (!Array.isArray(root.results)) {
        return { ok: false, error: "malformed" };
    }
    var results = [];
    var seen = {};
    for (var i = 0; i < root.results.length && results.length < 8; ++i) {
        var item = root.results[i];
        if (!item || typeof item !== "object" || Array.isArray(item)) {
            continue;
        }
        var name = typeof item.name === "string" ? item.name.trim() : "";
        var latitude = finiteNumber(item.latitude);
        var longitude = finiteNumber(item.longitude);
        if (name.length === 0 || latitude === null || longitude === null
            || latitude < -90 || latitude > 90 || longitude < -180 || longitude > 180) {
            continue;
        }
        var admin1 = typeof item.admin1 === "string" ? item.admin1.trim() : "";
        var admin2 = typeof item.admin2 === "string" ? item.admin2.trim() : "";
        var country = typeof item.country === "string" ? item.country.trim() : "";
        var countryCode = typeof item.country_code === "string" ? item.country_code.trim() : "";
        var timezone = typeof item.timezone === "string" ? item.timezone.trim() : "";
        var lat = roundCoordinate(latitude);
        var lon = roundCoordinate(longitude);
        var displayParts = [name];
        if (admin1.length > 0 && admin1.toLowerCase() !== name.toLowerCase()) {
            displayParts.push(admin1);
        }
        if (country.length > 0 && country.toLowerCase() !== name.toLowerCase()) {
            displayParts.push(country);
        }
        var displayName = displayParts.join(", ");
        var key = displayName.toLowerCase() + "|" + String(lat) + "|" + String(lon);
        if (seen[key]) {
            continue;
        }
        seen[key] = true;
        results.push({
            name: name,
            displayName: displayName,
            admin1: admin1,
            admin2: admin2,
            country: country,
            countryCode: countryCode,
            latitude: lat,
            longitude: lon,
            timezone: timezone
        });
    }
    if (results.length === 0 && root.results.length > 0) {
        return { ok: false, error: "malformed" };
    }
    return { ok: true, results: results };
}

function normalizeManualLocation(latitude, longitude, label) {
    var location = parseLocation(latitude, longitude);
    if (!location.valid) {
        return { valid: false, latitude: "", longitude: "", locationName: "" };
    }
    var latText = formatCoordinate(location.latitude);
    var lonText = formatCoordinate(location.longitude);
    var displayName = label === undefined || label === null ? "" : String(label).trim();
    if (displayName.length === 0) {
        displayName = latText + ", " + lonText;
    }
    if (displayName.length > 80) {
        displayName = displayName.slice(0, 80).trim();
    }
    return {
        valid: true,
        latitude: latText,
        longitude: lonText,
        locationName: displayName
    };
}

function applyLocationConfig(config, latitude, longitude, locationName) {
    if (!config) {
        return false;
    }
    var normalized = normalizeManualLocation(latitude, longitude, locationName);
    if (!normalized.valid) {
        return false;
    }
    config.weatherLatitude = normalized.latitude;
    config.weatherLongitude = normalized.longitude;
    config.weatherLocationName = normalized.locationName;
    if (typeof config.writeConfig === "function") {
        config.writeConfig();
    }
    return true;
}

function clearLocationConfig(config) {
    if (!config) {
        return false;
    }
    config.weatherLatitude = "";
    config.weatherLongitude = "";
    config.weatherLocationName = "";
    if (typeof config.writeConfig === "function") {
        config.writeConfig();
    }
    return true;
}

function migrateLegacyWeatherConfig(target, legacy) {
    if (!target) {
        return { migrated: false, changed: false };
    }
    if (legacy === undefined || legacy === null) {
        return { migrated: false, changed: false };
    }
    if (target.weatherLegacyMigrated === true) {
        return { migrated: true, changed: false };
    }
    const targetLocation = parseLocation(target.weatherLatitude, target.weatherLongitude);
    if (!targetLocation.valid) {
        const legacyLocation = parseLocation(legacy.weatherLatitude, legacy.weatherLongitude);
        if (legacyLocation.valid) {
            target.weatherLatitude = formatCoordinate(legacyLocation.latitude);
            target.weatherLongitude = formatCoordinate(legacyLocation.longitude);
            const legacyName = typeof legacy.weatherLocationName === "string"
                ? legacy.weatherLocationName.trim()
                : "";
            if (legacyName.length > 0) {
                target.weatherLocationName = legacyName;
            }
            if (typeof legacy.weatherEnabled === "boolean") {
                target.weatherEnabled = legacy.weatherEnabled;
            }
            if (legacy.weatherUnits !== undefined && legacy.weatherUnits !== null) {
                target.weatherUnits = normalizeUnits(legacy.weatherUnits);
            }
            const legacyMinutes = Number(legacy.weatherRefreshMinutes);
            if (Number.isFinite(legacyMinutes)) {
                target.weatherRefreshMinutes = clampRefreshMinutes(legacyMinutes);
            }
        }
    }
    target.weatherLegacyMigrated = true;
    if (typeof target.writeConfig === "function") {
        target.writeConfig();
    }
    return { migrated: true, changed: true };
}
