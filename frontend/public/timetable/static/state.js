export let BELLS = {
    0: { start: "7:25", end: "8:10" },
    1: { start: "8:15", end: "9:00" },
    2: { start: "9:10", end: "9:55" },
    3: { start: "10:05", end: "10:50" },
    4: { start: "11:05", end: "11:50" },
    5: { start: "12:00", end: "12:45" },
    6: { start: "12:55", end: "13:40" },
    7: { start: "13:50", end: "14:35" },
    8: { start: "14:40", end: "15:25" },
    9: { start: "15:30", end: "16:15" },
    10: { start: "16:15", end: "17:00" }
};
export function setBells(newBells) { BELLS = newBells; }

export let TODAY_TYPE = null;
export function setTodayLessonsType(val) { TODAY_TYPE = val; }

export let TOMORROW_TYPE = null;
export function setTomorrowLessonsType(val) { TOMORROW_TYPE = val; }

export let REFRESH_INTERVAL = 60000;
export function setRefreshInterval(val) { REFRESH_INTERVAL = val; }

export let colorsEnabled = localStorage.getItem('subjectColors') !== 'false';
export function setColorsEnabled(val) {
    colorsEnabled = val;
    localStorage.setItem('subjectColors', val ? 'true' : 'false');
}

export const currentState = {
    type: null,
    id: null,
    data: [],
    substitutionsData: [],
    groupAbsencesData: [],
    roomReservationsData: [],
    selectedGroups: new Set()
};

export const appData = {
    classes: [],
    teachers: [],
    rooms: [],
    groups: []
};

export const DOM = {
    classSelect: document.getElementById('class-selector'),
    teacherSelect: document.getElementById('teacher-selector'),
    roomSelect: document.getElementById('room-selector'),
    scheduleSubtitle: document.getElementById('schedule-subtitle'),
    currentDateDisplay: document.getElementById('current-date-display'),
    countdown: document.getElementById('countdown-timer'),
    scheduleBody: document.getElementById('schedule-body'),
    filtersContainer: document.getElementById('filters-container'),
    groupCheckboxes: document.getElementById('group-checkboxes'),
    overlay: document.getElementById('loading-overlay'),
    substitutionsSection: document.getElementById('substitutions-section'),
    substitutionsContainer: document.getElementById('substitutions-container'),
    separator: document.querySelector('.time-separator'),
    shortenInfo: document.getElementById('shorten-info'),
    groupAbsencesSection: document.getElementById('group-absences-section'),
    groupAbsencesContainer: document.getElementById('group-absences-container'),
    roomReservationsSection: document.getElementById('room-reservations-section'),
    roomReservationsContainer: document.getElementById('room-reservations-container'),
    scheduleWrapper: document.querySelector('.schedule-wrapper'),
    scheduleTable: document.getElementById('schedule-table'),
};