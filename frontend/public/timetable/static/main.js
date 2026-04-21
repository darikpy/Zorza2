import {
    appData,
    colorsEnabled,
    currentState,
    DOM,
    REFRESH_INTERVAL,
    setBells,
    setColorsEnabled,
    setRefreshInterval,
    setTodayLessonsType,
    setTomorrowLessonsType
} from './state.js';
import {fetchGroupAbsences, fetchRoomReservations, fetchScheduleData} from './api.js';
import {
    extractAndRenderGroups,
    renderGroupAbsences,
    renderRoomReservations,
    renderSchedule,
    renderSubstitutions,
    startClock,
    updateTitles
} from './render.js';
import {colorToHex, subjectColor} from './utils.js';

// Track if user scrolled horizontally
let hasUserHorizontalScroll = false;
// Track if scroll is programmatic
let isProgrammaticScroll = false;
// Debounce timer for resize
let resizeDebounceId = null;

function isMobileViewport() {
    // Check if mobile viewport
    return window.matchMedia('(max-width: 900px)').matches;
}

function getCurrentSchoolDayIndex() {
    // Map JS day to school day index
    const day = new Date().getDay();
    if (day === 0 || day === 6) return 0; // Weekend -> Monday
    return day - 1; // Monday..Friday -> 0..4
}

function centerScheduleOnCurrentDay({ smooth = false, force = false } = {}) {
    // Center schedule table on current day (mobile)
    const wrapper = DOM.scheduleWrapper;
    const table = DOM.scheduleTable;
    if (!wrapper || !table || !isMobileViewport()) return;
    if (hasUserHorizontalScroll && !force) return;

    const dayIndex = getCurrentSchoolDayIndex();
    const dayHeader = table.querySelector(`th.col-day[data-day="${dayIndex}"]`);
    if (!dayHeader) return;

    const maxScrollLeft = Math.max(0, wrapper.scrollWidth - wrapper.clientWidth);
    const targetLeft = Math.max(
        0,
        Math.min(maxScrollLeft, dayHeader.offsetLeft + (dayHeader.offsetWidth / 2) - (wrapper.clientWidth / 2))
    );

    isProgrammaticScroll = true;
    wrapper.scrollTo({ left: targetLeft, behavior: smooth ? 'smooth' : 'auto' });
    window.setTimeout(() => {
        isProgrammaticScroll = false;
    }, smooth ? 350 : 0);
}

function initMobileScheduleAutoScroll() {
    // Enable auto-scroll for mobile schedule
    const wrapper = DOM.scheduleWrapper;
    if (!wrapper) return;

    wrapper.addEventListener('scroll', () => {
        if (isProgrammaticScroll) return;
        hasUserHorizontalScroll = true;
    }, { passive: true });

    window.requestAnimationFrame(() => {
        window.requestAnimationFrame(() => {
            centerScheduleOnCurrentDay({ force: true });
        });
    });

    window.addEventListener('resize', () => {
        if (resizeDebounceId) window.clearTimeout(resizeDebounceId);
        resizeDebounceId = window.setTimeout(() => {
            centerScheduleOnCurrentDay();
        }, 150);
    });
}

export function updateDefaultButtonVisibility() {
    // Show/hide default button based on current URL
    const saved = localStorage.getItem('defaultTimetable');
    const btn = document.getElementById('set-default-btn');
    if (btn) {
        if (saved === window.location.href) {
            btn.style.visibility = 'hidden';
        } else {
            btn.style.visibility = 'visible';
        }
    }
}

function saveDefaultSchedule() {
    // Save current timetable as default
    localStorage.setItem('defaultTimetable', window.location.href);
    document.cookie = `defaultTimetable=${window.location.href}; path=/timetable; max-age=31536000`; 
    updateDefaultButtonVisibility();
}

function initColorModal() {
    const btn = document.getElementById('subject-colors-btn');
    const modal = document.getElementById('color-picker-modal');
    const closeBtn = document.getElementById('color-modal-close');
    const toggleBtn = document.getElementById('color-toggle-btn');
    const subjectsList = document.getElementById('color-subjects-list');
    const iroContainer = document.getElementById('color-iro-container');
    const iroSubjectName = document.getElementById('color-iro-subject-name');
    if (!btn || !modal) return;

    let iroPicker = null;
    let selectedSwatch = null;
    let selectedShort = null;
    let isSilent = false; // suppress color:change while programmatically setting color

    function initIroPicker() {
        if (iroPicker || !window.iro) return;
        iroPicker = new window.iro.ColorPicker('#color-iro-picker', {
            width: 200,
            color: '#4da8dc',
            layout: [
                { component: window.iro.ui.Wheel },
                { component: window.iro.ui.Slider, options: { sliderType: 'value' } },
            ],
            borderWidth: 1,
            borderColor: '#2a313e',
            handleRadius: 8,
        });

        iroPicker.on('color:change', color => {
            if (isSilent || !selectedShort) return;
            const hex = color.hexString;
            if (selectedSwatch) selectedSwatch.style.background = hex;
            localStorage.setItem('subjectColor_' + selectedShort, hex);
            renderSchedule();
        });
    }

    function selectSwatch(swatchEl, short, name) {
        if (selectedSwatch) selectedSwatch.classList.remove('selected');
        selectedSwatch = swatchEl;
        selectedShort = short;
        swatchEl.classList.add('selected');

        if (iroSubjectName) iroSubjectName.textContent = name;
        if (iroContainer) iroContainer.style.display = 'flex';

        initIroPicker();
        if (iroPicker) {
            isSilent = true;
            iroPicker.color.hexString = colorToHex(subjectColor(short));
            isSilent = false;
        }
    }

    function updateToggleBtn() {
        toggleBtn.textContent = colorsEnabled ? 'Wyłącz' : 'Włącz';
        toggleBtn.classList.toggle('active', colorsEnabled);
    }

    function populateSubjects() {
        const seen = {};
        currentState.data.forEach(lesson => {
            if (lesson.subject_short && !seen[lesson.subject_short]) {
                seen[lesson.subject_short] = lesson.subject_name || lesson.subject_short;
            }
        });

        subjectsList.innerHTML = '';
        selectedSwatch = null;
        selectedShort = null;
        if (iroContainer) iroContainer.style.display = 'none';

        Object.entries(seen)
            .sort((a, b) => a[1].localeCompare(b[1], 'pl'))
            .forEach(([short, name]) => {
                const row = document.createElement('div');
                row.className = 'color-subject-row';

                const label = document.createElement('span');
                label.className = 'color-subject-name';
                label.textContent = name;

                const swatch = document.createElement('button');
                swatch.className = 'color-swatch-btn';
                swatch.style.background = colorToHex(subjectColor(short));
                swatch.title = 'Kliknij, aby zmienić kolor';
                swatch.type = 'button';

                swatch.addEventListener('click', () => selectSwatch(swatch, short, name));

                row.appendChild(label);
                row.appendChild(swatch);
                subjectsList.appendChild(row);
            });
    }

    function openModal() {
        populateSubjects();
        updateToggleBtn();
        modal.style.display = 'flex';
        document.body.style.overflow = 'hidden';
    }

    function closeModal() {
        modal.style.display = 'none';
        document.body.style.overflow = '';
    }

    btn.addEventListener('click', openModal);
    closeBtn.addEventListener('click', closeModal);
    modal.addEventListener('click', e => { if (e.target === modal) closeModal(); });
    toggleBtn.addEventListener('click', () => {
        setColorsEnabled(!colorsEnabled);
        updateToggleBtn();
        renderSchedule();
    });
}

function init() {
    // Main initialization logic
    // alert();
    const rawData = document.getElementById('initial-data').textContent;
    const initialData = JSON.parse(rawData);

    appData.classes = initialData.classes;
    appData.teachers = initialData.teachers;
    appData.rooms = initialData.rooms;
    appData.groups = initialData.groups;
    
    // Sort teachers by last name, then first name
    appData.teachers.sort((a, b) => {
      const cmp = a.second_name.localeCompare(b.second_name);
      return cmp !== 0 ? cmp : a.first_name.localeCompare(b.first_name);
    });

    // Build bells map from data
    const bellsMap = initialData.bells_data.bells.reduce((acc, bell) => {
        acc[bell.number] = { start: bell.start, end: bell.end };
        return acc;
    }, {});
    setBells(bellsMap);
    setTodayLessonsType(initialData.bells_data.today_lessons_type);
    setTomorrowLessonsType(initialData.bells_data.tomorrow_lessons_type);

    currentState.type = initialData.entity_type;
    currentState.id = initialData.entity_id;
    currentState.data = initialData.schedule || [];
    currentState.substitutionsData = initialData.substitutions || [];
    currentState.groupAbsencesData = initialData.group_absences || [];
    currentState.roomReservationsData = initialData.room_reservations || [];

    // Pre-populate selected groups from server-parsed URL param (avoids JS re-parsing + re-render flicker)
    if (initialData.selected_groups && initialData.selected_groups.length > 0) {
        currentState.selectedGroups = new Set(initialData.selected_groups);
    }
    
    // Clear substitution data only for weekdays that have already passed.
    // Weekends return todayWeekday = -1 meaning next week is all future (nothing to clear).
    // If a lesson has a sub_date that is today or in the future, keep it regardless of day_of_week
    // (e.g. next Wednesday's substitution should not be wiped just because today is Thursday).
    const realToday = new Date().getDay();
    const todayWeekday = (realToday === 0 || realToday === 6) ? -1 : realToday - 1; // Mon=0…Fri=4
    const todayMidnight = new Date();
    todayMidnight.setHours(0, 0, 0, 0);
    currentState.data.forEach(l => {
        if (todayWeekday >= 0 && l.day_of_week < todayWeekday) {
            if (l.sub_date) {
                const subDate = new Date(l.sub_date);
                subDate.setHours(0, 0, 0, 0);
                if (subDate >= todayMidnight) return; // future-dated substitution — keep it
            }
            // Clear substitution fields for past lessons
            l.is_canceled = false;
            l.sub_subject_name = null;
            l.sub_teacher_id = null;
            l.sub_teacher_initials = null;
            l.sub_teacher_full_name = null;
            l.sub_room_short = null;
            l.sub_room_full = null;
        }
    });

    initColorModal();

    const defaultBtn = document.getElementById('set-default-btn');
    if (defaultBtn) {
        defaultBtn.addEventListener('click', saveDefaultSchedule);
        updateDefaultButtonVisibility();
    }

    if (currentState.type && currentState.id) {
        updateTitles(currentState.type, currentState.id);
        extractAndRenderGroups(currentState.type);
        renderSchedule();
        renderSubstitutions();
        renderGroupAbsences();
        renderRoomReservations();
    }

    startClock();
    initMobileScheduleAutoScroll();

    // Reset all selectors to first option
    const resetSelectors = () => {
        if (DOM.classSelect) DOM.classSelect.selectedIndex = 0;
        if (DOM.teacherSelect) DOM.teacherSelect.selectedIndex = 0;
        if (DOM.roomSelect) DOM.roomSelect.selectedIndex = 0;
    };

    // Change handlers for selectors
    DOM.classSelect.addEventListener('change', (e) => {
        const value = e.target.value;
        resetSelectors();
        window.location.href = `/timetable/class/${value}`;
    });
    DOM.teacherSelect.addEventListener('change', (e) => {
        const value = e.target.value;
        resetSelectors();
        window.location.href = `/timetable/teacher/${value}`;
    });
    DOM.roomSelect.addEventListener('change', (e) => {
        const value = e.target.value;
        resetSelectors();
        window.location.href = `/timetable/room/${value}`;
    });

    // Restore selector state on back/forward navigation
    window.addEventListener('pageshow', (e) => {
        if (!e.persisted) return;
        resetSelectors();
        if (currentState.type === 'class' && DOM.classSelect) DOM.classSelect.value = String(currentState.id);
        else if (currentState.type === 'teacher' && DOM.teacherSelect) DOM.teacherSelect.value = String(currentState.id);
        else if (currentState.type === 'room' && DOM.roomSelect) DOM.roomSelect.value = String(currentState.id);
    });

    // Sort teacher selector options alphabetically
    const teacherOptions = Array.from(DOM.teacherSelect.options).filter(o => o.value !== '');
    teacherOptions.sort((a, b) => a.text.localeCompare(b.text, undefined, { sensitivity: 'base' }));
    const selectedTeacher = DOM.teacherSelect.value;
    teacherOptions.forEach(o => DOM.teacherSelect.appendChild(o));
    DOM.teacherSelect.value = selectedTeacher;
    
    // Setup auto-refresh interval
    const refreshInterval = initialData?.refresh_interval || REFRESH_INTERVAL;
    setRefreshInterval(refreshInterval);
    if (REFRESH_INTERVAL > 0) {
        let intervalId = null;
    
        // Fetch all schedule data
        const fetchData = () => {
            if (currentState.type && currentState.id) {
                fetchScheduleData(currentState.type, currentState.id, false, false);
                fetchGroupAbsences();
                fetchRoomReservations();
            }
        };
    
        // Start polling if not already started
        const startPolling = () => {
            if (!intervalId) {
                intervalId = setInterval(fetchData, REFRESH_INTERVAL);
            }
        };
    
        // Stop polling
        const stopPolling = () => {
            if (intervalId) {
                clearInterval(intervalId);
                intervalId = null;
            }
        };

        if (document.visibilityState === 'visible') {
            startPolling();
        }

        document.addEventListener('visibilitychange', () => {
            if (document.visibilityState === 'visible') {
                fetchData();
                startPolling();
            } else {
                stopPolling();
            }
        });
    }
}

const observer = new MutationObserver(() => {
    document.querySelectorAll('.meta-left').forEach(el => {
        if (el.textContent.toLowerCase().includes('grupa') && !el.closest('.menu-row')?.classList.contains('group-wrapped')) {
            el.closest('.menu-row')?.classList.add('group-wrapped');
        }
    });
});
observer.observe(document.body, { childList: true, subtree: true });

document.addEventListener('DOMContentLoaded', init);
