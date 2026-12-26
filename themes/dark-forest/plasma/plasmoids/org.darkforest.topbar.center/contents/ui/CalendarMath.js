// SPDX-License-Identifier: MIT
// Copyright (c) 2026 NeonMC23

.pragma library

function normalizeWeekday(weekday) {
    return ((Number(weekday) % 7) + 7) % 7;
}

function isLeapYear(year) {
    return (year % 4 === 0 && year % 100 !== 0) || year % 400 === 0;
}

function daysInMonth(year, month) {
    switch (month) {
    case 1:
        return isLeapYear(year) ? 29 : 28;
    case 3:
    case 5:
    case 8:
    case 10:
        return 30;
    default:
        return 31;
    }
}

function makeDate(year, month, day) {
    // Start from a safe year and use setFullYear so years 0-99 are not mapped
    // to 1900-1999. Noon avoids local DST transitions around midnight.
    const date = new Date(2000, 0, 1, 12, 0, 0, 0);
    date.setFullYear(year, month, day);
    return date;
}

function addMonths(year, month, delta) {
    const absolute = year * 12 + month + delta;
    const targetYear = Math.floor(absolute / 12);
    return {
        year: targetYear,
        month: absolute - targetYear * 12
    };
}

function weekdayOrder(firstDayOfWeek) {
    const start = normalizeWeekday(firstDayOfWeek);
    const order = [];
    for (let i = 0; i < 7; ++i) {
        order.push((start + i) % 7);
    }
    return order;
}

function monthYearLabel(locale, year, month, monthFormat) {
    return String(locale.standaloneMonthName(month, monthFormat)) + " " + String(year);
}

function buildMonthGrid(year, month, firstDayOfWeek) {
    const start = normalizeWeekday(firstDayOfWeek);
    const leading = (makeDate(year, month, 1).getDay() - start + 7) % 7;
    const cells = [];

    // Six weeks keep the popup height stable while every month fits.
    for (let i = 0; i < 42; ++i) {
        const date = makeDate(year, month, 1 - leading + i);
        const cellYear = date.getFullYear();
        const cellMonth = date.getMonth();
        cells.push({
            year: cellYear,
            month: cellMonth,
            day: date.getDate(),
            weekday: date.getDay(),
            inMonth: cellYear === year && cellMonth === month,
            date: date
        });
    }

    return cells;
}
